#!/usr/bin/env python3
"""Apply Vela's MicroG account + Sync port to the pinned Chromium 158 tree.

Run after the pinned Bare patch series. The transformations are deliberately
strict: if Chromium changes an expected anchor, stop rather than silently
producing a half-patched browser.
"""
from pathlib import Path
import sys


def read(path):
    return path.read_text(encoding="utf-8")


def write(path, content):
    path.write_text(content, encoding="utf-8")


def replace_once(path, old, new, label):
    content = read(path)
    if new in content:
        return
    count = content.count(old)
    if count != 1:
        raise SystemExit(
            f"{label}: expected one source anchor in {path}, found {count}"
        )
    write(path, content.replace(old, new, 1))


def insert_before_once(path, anchor, insertion, marker, label):
    content = read(path)
    if marker in content:
        return
    if content.count(anchor) != 1:
        raise SystemExit(f"{label}: expected one insertion point in {path}")
    write(path, content.replace(anchor, insertion + anchor, 1))


def insert_after_once(path, anchor, insertion, marker, label):
    content = read(path)
    if marker in content:
        return
    if content.count(anchor) != 1:
        raise SystemExit(f"{label}: expected one insertion point in {path}")
    write(path, content.replace(anchor, anchor + insertion, 1))


def main():
    if len(sys.argv) != 2:
        raise SystemExit("usage: apply-microg.py <chromium-src>")
    src = Path(sys.argv[1]).resolve()
    overlay = Path(__file__).resolve().parent.parent / "patches" / "microg"

    manifest = src / "chrome/android/java/AndroidManifest.xml"
    listener = src / (
        "chrome/android/java/src/org/chromium/chrome/browser/services/gcm/"
        "ChromeGcmListenerService.java"
    )
    signin_build = src / "components/signin/public/android/BUILD.gn"
    facade_provider = src / (
        "components/signin/public/android/java/src/org/chromium/components/signin/"
        "AccountManagerFacadeProvider.java"
    )
    signin_manager = src / (
        "chrome/browser/signin/services/android/java/src/org/chromium/chrome/"
        "browser/signin/services/SigninManagerImpl.java"
    )
    reconcilor = src / "components/signin/core/browser/account_reconcilor.cc"
    tracker = src / (
        "components/signin/internal/identity_manager/account_tracker_service.cc"
    )

    trusted_vault_build = src / "components/trusted_vault/android/BUILD.gn"
    trusted_vault_client = src / (
        "components/trusted_vault/android/java/src/org/chromium/components/trusted_vault/"
        "TrustedVaultClient.java"
    )
    trusted_vault_java_dir = src / (
        "components/trusted_vault/android/java/src/org/chromium/components/trusted_vault"
    )

    required = [
        manifest, listener, signin_build, facade_provider, signin_manager,
        reconcilor, tracker, trusted_vault_build, trusted_vault_client,
        overlay / "MicroGAccountManagerDelegate.java",
        overlay / "MicroGTrustedVaultBackend.java",
        overlay / "MicroGTrustedVaultBackendFactory.java",
        overlay / "AndroidManifest-metadata.xml",
    ]
    missing = [str(path) for path in required if not path.is_file()]
    if missing:
        raise SystemExit("MicroG port: missing required source files:\n" + "\n".join(missing))

    if "ServiceLoaderUtil.maybeCreate(BackendFactory.class)" not in read(trusted_vault_client):
        raise SystemExit(
            "MicroG Trusted Vault: Chromium's TrustedVaultClient backend hook changed"
        )

    # 1. Make the installed MicroG packages visible to PackageManager and allow
    #    their account/message interfaces to be queried.
    insert_after_once(
        manifest,
        '    <uses-permission android:name="android.permission.ACCESS_NETWORK_STATE" />\n',
        (
            '    <uses-permission android:name="android.permission.FAKE_PACKAGE_SIGNATURE" />\n'
            '    <uses-permission android:name="app.revanced.android.c2dm.permission.RECEIVE" />\n'
            '    <uses-permission android:name="org.microg.android.c2dm.permission.RECEIVE" />\n'
        ),
        "app.revanced.android.c2dm.permission.RECEIVE",
        "MicroG permissions",
    )

    old_queries = """    {% if channel in ['default'] %}
      <!--
        Android 11 (R) restricts querying for installed packages. WebXR uses
        ARCore and/or GVR, and needs to be able to check their installation
        status so that it can show install/update infobars if necessary.
        Official builds (stable, beta, dev, canary) handle this differently,
        this setting is for locally deployed ToT builds only.

        TODO(crbug.com/40715928): remove if this is replaced by an
        alternate mechanism.
      -->
      <queries>
        {% if enable_vr == "true" %}
          <package android:name="com.google.vr.vrcore" />
        {% endif %}
      </queries>
    {% endif %}
"""
    new_queries = """    <queries>
      {% if channel in ['default'] %}
      <!--
        Android 11 (R) restricts querying for installed packages. WebXR uses
        ARCore and/or GVR, and needs to be able to check their installation
        status so that it can show install/update infobars if necessary.
        Official builds (stable, beta, dev, canary) handle this differently,
        this setting is for locally deployed ToT builds only.

        TODO(crbug.com/40715928): remove if this is replaced by an
        alternate mechanism.
      -->
        {% if enable_vr == "true" %}
          <package android:name="com.google.vr.vrcore" />
        {% endif %}
      {% endif %}
      <package android:name="com.google.android.gms" />
      <package android:name="app.revanced.android.gms" />
      <package android:name="org.microg.gms" />
    </queries>
"""
    replace_once(manifest, old_queries, new_queries, "MicroG package visibility")

    # 2. Restore the three Chromium GCM services removed by Bare's de-Googling
    #    patch. Keep them only for Sync invalidations; Bare's separate Web Push
    #    distributor remains unchanged.
    notification_service = (
        '        <service android:name="org.chromium.chrome.browser.notifications.NotificationService"'
    )
    services = ""
    if 'android:name="org.chromium.chrome.browser.services.gcm.ChromeGcmListenerService"' not in read(manifest):
        services += """        <service android:name="org.chromium.chrome.browser.services.gcm.ChromeGcmListenerService"
            android:exported="false">
            <intent-filter>
                <action android:name="com.google.firebase.MESSAGING_EVENT" />
            </intent-filter>
        </service>
"""
    if 'android:name="org.chromium.chrome.browser.services.gcm.GCMBackgroundService"' not in read(manifest):
        services += """        <service android:name="org.chromium.chrome.browser.services.gcm.GCMBackgroundService"
            android:exported="false"/>
"""
    if 'android:name="org.chromium.chrome.browser.services.gcm.InvalidationGcmUpstreamSender"' not in read(manifest):
        services += """        <service android:name="org.chromium.chrome.browser.services.gcm.InvalidationGcmUpstreamSender"
            android:exported="false"/>
"""

    receivers = ""
    if "ReVancedInstanceIdReceiver" not in read(manifest):
        receivers += """        <receiver
            android:name="org.chromium.chrome.browser.services.gcm.ChromeGcmListenerService$ReVancedInstanceIdReceiver"
            android:exported="true"
            android:permission="app.revanced.android.c2dm.permission.SEND">
            <intent-filter>
                <action android:name="app.revanced.android.c2dm.intent.RECEIVE" />
            </intent-filter>
        </receiver>
"""
    if "MicroGInstanceIdReceiver" not in read(manifest):
        receivers += """        <receiver
            android:name="org.chromium.chrome.browser.services.gcm.ChromeGcmListenerService$MicroGInstanceIdReceiver"
            android:exported="true"
            android:permission="org.microg.android.c2dm.permission.SEND">
            <intent-filter>
                <action android:name="org.microg.android.c2dm.intent.RECEIVE" />
            </intent-filter>
        </receiver>
"""
    if services:
        insert_before_once(
            manifest, notification_service, services,
            'android:name="org.chromium.chrome.browser.services.gcm.ChromeGcmListenerService"',
            "MicroG GCM service declarations",
        )
    if receivers:
        insert_before_once(
            manifest, notification_service, receivers,
            "ReVancedInstanceIdReceiver",
            "MicroG GCM receiver declarations",
        )

    # 3. Supply the public Chrome package identity hints consumed by supported
    #    MicroG builds. The app itself remains org.velabrowser.android.
    metadata = read(overlay / "AndroidManifest-metadata.xml")
    metadata = "\n".join(line for line in metadata.splitlines() if not line.lstrip().startswith("<!--"))
    insert_before_once(
        manifest,
        "      {% block extra_application_definitions_for_test %}",
        metadata.rstrip() + "\n\n",
        'android:name="fake-signature"',
        "MicroG package identity metadata",
    )

    # 4. Forward ReVanced MicroG and MicroG-RE invalidation broadcasts through
    #    Chromium's existing Firebase receiver implementation.
    insert_after_once(
        listener,
        "import android.annotation.SuppressLint;\n",
        (
            "import android.content.BroadcastReceiver;\n"
            "import android.content.Context;\n"
            "import android.content.Intent;\n\n"
        ),
        "import android.content.BroadcastReceiver;",
        "MicroG receiver imports",
    )
    insert_before_once(
        listener,
        "import org.chromium.build.annotations.IdentifierNameString;",
        "import com.google.firebase.iid.FirebaseInstanceIdReceiver;\n\n",
        "import com.google.firebase.iid.FirebaseInstanceIdReceiver;",
        "Firebase receiver import",
    )
    old_constructor = """    public ChromeGcmListenerService() {
        super(sImplClassName);
    }
}"""
    new_constructor = """    public ChromeGcmListenerService() {
        super(sImplClassName);
    }

    private static void forwardMicroGMessage(Context context, Intent intent) {
        Intent firebaseIntent = new Intent(intent);
        firebaseIntent.setAction("com.google.android.c2dm.intent.RECEIVE");
        new FirebaseInstanceIdReceiver().onReceive(context, firebaseIntent);
    }

    public static class ReVancedInstanceIdReceiver extends BroadcastReceiver {
        @Override
        public void onReceive(Context context, Intent intent) {
            forwardMicroGMessage(context, intent);
        }
    }

    public static class MicroGInstanceIdReceiver extends BroadcastReceiver {
        @Override
        public void onReceive(Context context, Intent intent) {
            forwardMicroGMessage(context, intent);
        }
    }
}"""
    replace_once(listener, old_constructor, new_constructor, "MicroG message forwarding")

    # 5. Add the account/token provider and select it directly. Desktop Android
    #    builds do not use Chromium's account-delegate migration path.
    delegate_target = src / (
        "components/signin/public/android/java/src/org/chromium/components/signin/"
        "MicroGAccountManagerDelegate.java"
    )
    delegate_source = read(overlay / "MicroGAccountManagerDelegate.java")
    if delegate_target.exists():
        if read(delegate_target) != delegate_source:
            raise SystemExit(f"MicroG delegate already exists with different content: {delegate_target}")
    else:
        write(delegate_target, delegate_source)

    insert_after_once(
        signin_build,
        '    "java/src/org/chromium/components/signin/ConnectionRetry.java",\n',
        '    "java/src/org/chromium/components/signin/MicroGAccountManagerDelegate.java",\n',
        "MicroGAccountManagerDelegate.java",
        "MicroG delegate GN source",
    )
    replace_once(
        facade_provider,
        """            AccountManagerDelegate delegate =
                    ServiceLoaderUtil.maybeCreate(AccountManagerDelegate.class);
            if (delegate == null) {
                delegate = new NullAccountManagerDelegate();
            }""",
        "            AccountManagerDelegate delegate = new MicroGAccountManagerDelegate();",
        "MicroG account delegate selection",
    )
    content = read(facade_provider)
    if "import org.chromium.base.ServiceLoaderUtil;\n" in content:
        write(facade_provider, content.replace("import org.chromium.base.ServiceLoaderUtil;\n", "", 1))

    # 6. Reconcile accounts by canonical email when MicroG and Google's Gaia IDs
    #    differ. This prevents Chromium from signing out after an account refresh.
    signin_anchor = """        if (AccountUtils.findAccountByGaiaId(accounts, primaryAccountInfo.getGaiaId()) != null) {
            // The primary account is still on the device, reseed accounts.
            seedThenReloadAllAccountsFromSystem(accounts, primaryAccountInfo.getId());
            return;
        }
"""
    signin_reconcile = """        AccountInfo matchedByEmail =
                AccountUtils.findAccountByEmail(accounts, primaryAccountInfo.getEmail());
        if (matchedByEmail != null) {
            Log.i(
                    TAG,
                    "Primary account Gaia ID mismatch, but email found; keeping signed in for MicroG.");
            List<AccountInfo> reconciled = new ArrayList<>(accounts);
            reconciled.set(reconciled.indexOf(matchedByEmail), primaryAccountInfo);
            seedThenReloadAllAccountsFromSystem(
                    reconciled, CoreAccountInfo.getIdFrom(primaryAccountInfo));
            return;
        }
"""
    replace_once(signin_manager, signin_anchor, signin_anchor + signin_reconcile, "MicroG sign-in reconciliation")

    insert_before_once(
        signin_manager,
        "import org.chromium.components.signin.AccountManagerFacade;\n",
        "import org.chromium.components.signin.MicroGAccountManagerDelegate;\n",
        "MicroGAccountManagerDelegate;",
        "MicroG native sign-in availability import",
    )
    replace_once(
        signin_manager,
        """        return !ExternalAuthUtils.getInstance()
                .isGooglePlayServicesMissing(ContextUtils.getApplicationContext());""",
        """        return !ExternalAuthUtils.getInstance()
                .isGooglePlayServicesMissing(ContextUtils.getApplicationContext())
                || MicroGAccountManagerDelegate.isCompatibleGmsCoreInstalled();""",
        "MicroG native sign-in availability",
    )

    replace_once(
        reconcilor,
        "  if (trigger_ == Trigger::kForcedReconcile) {",
        "  if (trigger_ == Trigger::kForcedReconcile ||\n"
        "      trigger_ == Trigger::kEnableReconcile) {",
        "MicroG Sync reconcile trigger",
    )

    insert_after_once(
        tracker,
        '#include "google_apis/gaia/core_account_id.h"\n',
        '#include "google_apis/gaia/gaia_auth_util.h"\n',
        "google_apis/gaia/gaia_auth_util.h",
        "Canonical email comparison include",
    )
    replace_once(
        tracker,
        """  bool accounts_matching =
      user_info_copy.GetAccountId() == account_info.GetAccountId();""",
        """  bool accounts_matching =
      user_info_copy.GetAccountId() == account_info.GetAccountId() ||
      (!account_info.GetEmail().empty() &&
       gaia::AreEmailsSame(user_info_copy.GetEmail(), account_info.GetEmail()));""",
        "MicroG account matching by email",
    )
    replace_once(
        tracker,
        """  if (accounts_matching) {
    account_info.UpdateWith(user_info_copy);
  } else {""",
        """  if (accounts_matching) {
    if (user_info_copy.GetAccountId() != account_info.GetAccountId()) {
      if (account_info.GetAccountId().empty() &&
          !user_info_copy.GetAccountId().empty()) {
        account_info = AccountInfo::Builder(account_info)
                           .SetAccountId(user_info_copy.GetAccountId())
                           .Build();
      } else if (!account_info.GetAccountId().empty()) {
        user_info_copy = AccountInfo::Builder(user_info_copy)
                             .SetAccountId(account_info.GetAccountId())
                             .Build();
      }
    }
    account_info.UpdateWith(user_info_copy);
  } else {""",
        "MicroG account ID reconciliation",
    )

    # 7. Register a real Trusted Vault backend for Chrome Sync. The adapter talks to
    #    MicroG-RE/ReVanced GmsCore's Folsom service (service ID 172); it does not
    #    fake successful verification or modify Chromium's EmptyBackend globally.
    for filename in (
        "MicroGTrustedVaultBackend.java",
        "MicroGTrustedVaultBackendFactory.java",
    ):
        source = overlay / filename
        target = trusted_vault_java_dir / filename
        source_content = read(source)
        if target.exists():
            if read(target) != source_content:
                raise SystemExit(
                    f"MicroG Trusted Vault source already exists with different content: {target}"
                )
        else:
            write(target, source_content)

    insert_after_once(
        trusted_vault_build,
        """android_library("java") {
  srcjar_deps = [
    ":java_enums",
    ":jni_headers",
  ]
  sources = [
    "java/src/org/chromium/components/trusted_vault/TrustedVaultClient.java",
""",
        (
            '    "java/src/org/chromium/components/trusted_vault/MicroGTrustedVaultBackend.java",\n'
            '    "java/src/org/chromium/components/trusted_vault/MicroGTrustedVaultBackendFactory.java",\n'
        ),
        "MicroGTrustedVaultBackend.java",
        "MicroG Trusted Vault GN sources",
    )
    insert_after_once(
        trusted_vault_build,
        '    "//components/signin/public/android:java",\n',
        (
            '    "$google_play_services_package:google_play_services_base_java",\n'
            '    "$google_play_services_package:google_play_services_basement_java",\n'
        ),
        "google_play_services_basement_java",
        "MicroG Trusted Vault GMS binder dependencies",
    )

    print("MicroG account, token, Sync invalidation and Trusted Vault key-retrieval port applied.")
    print(
        "Trusted Vault key retrieval uses the Folsom service subset; recovery-method enrollment "
        "and opt-in flows remain unsupported."
    )
    print("Note: this is a source-level port; a full APK build and device Sync test are still required.")


if __name__ == "__main__":
    main()
