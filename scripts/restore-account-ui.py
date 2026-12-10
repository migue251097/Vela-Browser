#!/usr/bin/env python3
"""Restore Chromium's account UI and navigation on the pinned Bare overlay.

Strictly match reviewed source fragments. Never force sign-in or override
Chromium's account, policy, or credential checks.
"""
import json
import re
import sys
from pathlib import Path

EDITS = json.loads("[{\"path\":\"chrome/android/java/src/org/chromium/chrome/browser/settings/MainSettings.java\",\"old\":\"        // De-Googled build: remove the whole \\\"You and Google\\\" section. Sign-in\\n        // does not work here (no Google API keys) and Sync is not part of this\\n        // build, so the row and the Google services page only lead to features\\n        // that cannot function. The section header is removed too, otherwise an\\n        // empty heading is left behind.\\n        removePreferenceIfPresent(PREF_SIGN_IN);\\n        removePreferenceIfPresent(PREF_GOOGLE_SERVICES);\\n        removePreferenceIfPresent(PREF_ACCOUNT_AND_GOOGLE_SERVICES_SECTION);\\n\",\"neu\":\"        if (shouldShowSignInPref(getProfile())) {\\n            addPreferenceIfAbsent(PREF_SIGN_IN);\\n        } else {\\n            removePreferenceIfPresent(PREF_SIGN_IN);\\n        }\\n\"},{\"path\":\"chrome/browser/ui/android/toolbar/java/src/org/chromium/chrome/browser/toolbar/signin_button/SigninButtonMediator.java\",\"old\":\"        // De-Googled build: the avatar button is never shown.\\n        //\\n        // Its only action is \\\"Signed out. Opens options to sign in.\\\", and signing in\\n        // is deliberately not possible here, so the button is a dead end on every new\\n        // tab. Both properties are pinned to false rather than left to the page and\\n        // space checks, so the button is neither inflated nor made visible.\\n        //\\n        // updateButtonState() asserts IS_VISIBLE is false for off-the-record and null\\n        // profiles, which still holds.\\n        mShouldShowOnPage = false;\\n        mModel.set(SigninButtonProperties.SHOULD_SHOW_ON_PAGE, false);\\n        mModel.set(SigninButtonProperties.IS_VISIBLE, false);\\n\",\"neu\":\"        mShouldShowOnPage = shouldShowOnPage;\\n\\n        // INFLATE_BUTTON is true as long as the button should exist on the current page.\\n        mModel.set(SigninButtonProperties.SHOULD_SHOW_ON_PAGE, mShouldShowOnPage);\\n\\n        // SHOW_BUTTON depends on both page state and available space.\\n        mModel.set(SigninButtonProperties.IS_VISIBLE, mShouldShowOnPage && mHasSpaceToShow);\\n\"},{\"path\":\"chrome/android/java/src/org/chromium/chrome/browser/ui/AdaptiveToolbarUiCoordinator.java\",\"old\":\"        // Upstream builds the sign-in avatar twice and sSigninLevelUpButton chooses between\\n        // them. Patch 0020 pins the dedicated signin button off, which only covers the\\n        // enabled branch; with the field trial testing config off the flag falls back to its\\n        // disabled default and IdentityDiscController took the optional button slot on every\\n        // new tab page, opening a sign-in sheet. Registering only the adaptive controller\\n        // settles both branches, whatever the flag says.\\n        //\\n        // Registration is the suppression point rather than the button itself because the\\n        // bottom bar reads these same providers through patch 0101, and because a controller\\n        // that is never registered leaves nothing watching profile data for a button that is\\n        // never drawn. IdentityDiscController and the profile infrastructure under it are\\n        // unchanged.\\n        mButtonDataProviders = List.of(adaptiveToolbarButtonController);\\n\",\"neu\":\"        if (SigninFeatureMap.sSigninLevelUpButton.isEnabled()) {\\n            mButtonDataProviders = List.of(adaptiveToolbarButtonController);\\n        } else {\\n            IdentityDiscController identityDiscController =\\n                    new IdentityDiscController(\\n                            mActivity,\\n                            windowAndroid,\\n                            activityResultTracker,\\n                            deviceLockActivityLauncher,\\n                            profileSupplier,\\n                            bottomSheetController,\\n                            mModalDialogManagerSupplier.get(),\\n                            snackbarManagerSupplier.get(),\\n                            onSigninTapped);\\n            mButtonDataProviders = List.of(identityDiscController, adaptiveToolbarButtonController);\\n        }\\n\"},{\"path\":\"chrome/android/java/src/org/chromium/chrome/browser/ui/AdaptiveToolbarUiCoordinator.java\",\"imports\":[\"org.chromium.chrome.browser.identity_disc.IdentityDiscController\",\"org.chromium.components.signin.SigninFeatureMap\"]},{\"path\":\"chrome/android/java/res/xml/main_preferences.xml\",\"old\":\"    <org.chromium.components.browser_ui.settings.ChromeBasePreferenceCategory\\n        android:key=\\\"basics_section\\\"\\n\",\"neu\":\"    <org.chromium.components.browser_ui.settings.ChromeBasePreferenceCategory\\n        android:key=\\\"account_and_google_services_section\\\"\\n        android:order=\\\"1\\\"\\n        android:title=\\\"@string/prefs_section_account_and_google_services\\\"/>\\n    <org.chromium.chrome.browser.sync.settings.SignInPreference\\n        android:key=\\\"sign_in\\\"\\n        android:order=\\\"2\\\"/>\\n    <org.chromium.components.browser_ui.settings.ChromeBasePreference\\n        android:key=\\\"google_services\\\"\\n        android:order=\\\"4\\\"\\n        android:layout=\\\"@layout/account_management_account_row\\\"\\n        android:title=\\\"@string/prefs_google_services\\\"\\n        android:icon=\\\"@drawable/ic_google_services_48dp_with_bg\\\"\\n        android:fragment=\\\"org.chromium.chrome.browser.sync.settings.GoogleServicesSettings\\\"/>\\n\\n    <org.chromium.components.browser_ui.settings.ChromeBasePreferenceCategory\\n        android:key=\\\"basics_section\\\"\\n\"},{\"path\":\"chrome/android/java/src/org/chromium/chrome/browser/settings/MainSettings.java\",\"old\":\"        mBareLayout = !DeviceFormFactor.isNonMultiDisplayContextOnTablet(context);\\n\",\"neu\":\"        // Vela: retain Chromium's standard flat settings layout and account rows.\\n        mBareLayout = false;\\n\"},{\"path\":\"chrome/android/java/src/org/chromium/chrome/browser/settings/MainSettings.java\",\"old\":\"        // De-Googled build: the sign-in and Google services rows are gone from\\n        // main_preferences.xml, so findPreference returns null and none of the\\n        // wiring below runs. Upstream's code is kept behind the guard rather than\\n        // deleted, so this file still rebases cleanly onto a new Chromium.\\n\",\"neu\":\"\"},{\"path\":\"chrome/android/java/src/org/chromium/chrome/browser/settings/MainSettings.java\",\"old\":\"        setUpUpdateRow();\\n\",\"neu\":\"        ChromeBasePreference googleServicePreference = findPreference(PREF_GOOGLE_SERVICES);\\n        if (googleServicePreference != null) {\\n            googleServicePreference.setViewId(R.id.account_management_google_services_row);\\n        }\\n        setUpUpdateRow();\\n\"},{\"path\":\"chrome/android/java/src/org/chromium/chrome/browser/settings/SettingsNavigationImpl.java\",\"imports\":[\"org.chromium.chrome.browser.sync.settings.GoogleServicesSettings\",\"org.chromium.chrome.browser.sync.settings.ManageSyncSettings\",\"org.chromium.chrome.browser.sync.settings.PersonalizeGoogleServicesSettings\"]},{\"path\":\"chrome/android/java/src/org/chromium/chrome/browser/settings/SettingsNavigationImpl.java\",\"old\":\"            case SettingsFragment.GOOGLE_SERVICES:\\n                // Not offered in this build; fall through to main settings.\\n                return null;\\n\",\"neu\":\"            case SettingsFragment.GOOGLE_SERVICES:\\n                return GoogleServicesSettings.class;\\n\"},{\"path\":\"chrome/android/java/src/org/chromium/chrome/browser/settings/SettingsNavigationImpl.java\",\"old\":\"            case SettingsFragment.MANAGE_SYNC:\\n                // Not offered in this build; fall through to main settings.\\n                return null;\\n\",\"neu\":\"            case SettingsFragment.MANAGE_SYNC:\\n                return ManageSyncSettings.class;\\n\"},{\"path\":\"chrome/android/java/src/org/chromium/chrome/browser/settings/SettingsNavigationImpl.java\",\"old\":\"            case SettingsFragment.PERSONALIZE_GOOGLE_SERVICES:\\n                // Not offered in this build; fall through to main settings.\\n                return null;\\n\",\"neu\":\"            case SettingsFragment.PERSONALIZE_GOOGLE_SERVICES:\\n                return PersonalizeGoogleServicesSettings.class;\\n\"},{\"path\":\"chrome/android/java/src/org/chromium/chrome/browser/settings/SettingsFragmentRegistry.java\",\"imports\":[\"org.chromium.chrome.browser.sync.settings.GoogleServicesSettings\",\"org.chromium.chrome.browser.sync.settings.ManageSyncSettings\",\"org.chromium.chrome.browser.sync.settings.PersonalizeGoogleServicesSettings\",\"org.chromium.chrome.browser.signin.services.IdentityServicesProvider\",\"org.chromium.components.signin.identitymanager.IdentityManager\",\"org.chromium.chrome.browser.commerce.PriceNotificationSettingsFragment\",\"org.chromium.chrome.browser.contextualsearch.ContextualSearchSettingsFragment\"]},{\"path\":\"chrome/android/java/src/org/chromium/chrome/browser/settings/SettingsFragmentRegistry.java\",\"old\":\"        // De-Googled build: none of these pages is routable. MainSettings drops the\\n        // rows that led here, but the routes stayed live, and a deep link or a hit in\\n        // settings search still opened them.\\n\",\"neu\":\"        // Both pages describe the signed in account, and a URL can be typed or replayed from\\n        // history long after the user signed out, so neither is reachable without one.\\n        registerMapping(\\\"/account\\\", ManageSyncSettings.class)\\n                .availableWhen(SettingsFragmentRegistry::hasSignedInAccount);\\n        registerMapping(\\\"/account/personalize\\\", PersonalizeGoogleServicesSettings.class)\\n                .availableWhen(SettingsFragmentRegistry::hasSignedInAccount);\\n        registerMapping(\\\"/googleServices\\\", GoogleServicesSettings.class);\\n        registerMapping(\\\"/googleServices/priceTracking\\\", PriceNotificationSettingsFragment.class);\\n        registerMapping(\\\"/googleServices/contextualSearch\\\", ContextualSearchSettingsFragment.class);\\n\"},{\"path\":\"chrome/android/java/src/org/chromium/chrome/browser/settings/SettingsFragmentRegistry.java\",\"old\":\"    /** Whether {@code profile} has a signed in account for the account pages to describe. */\\n\",\"neu\":\"    /** Whether {@code profile} has a signed in account for the account pages to describe. */\\n    private static boolean hasSignedInAccount(Profile profile) {\\n        IdentityManager identityManager =\\n                IdentityServicesProvider.get().getIdentityManager(profile);\\n        return identityManager != null && identityManager.hasPrimaryAccount();\\n    }\\n\"},{\"path\":\"chrome/android/java/src/org/chromium/chrome/browser/settings/search/SearchIndexProviderRegistry.java\",\"imports\":[\"org.chromium.chrome.browser.sync.settings.GoogleServicesSettings\",\"org.chromium.chrome.browser.sync.settings.ManageSyncSettings\",\"org.chromium.chrome.browser.sync.settings.PersonalizeGoogleServicesSettings\"]},{\"path\":\"chrome/android/java/src/org/chromium/chrome/browser/settings/search/SearchIndexProviderRegistry.java\",\"old\":\"                    AccountManagementFragment.SEARCH_INDEX_DATA_PROVIDER,\\n\",\"neu\":\"                    AccountManagementFragment.SEARCH_INDEX_DATA_PROVIDER,\\n                    GoogleServicesSettings.SEARCH_INDEX_DATA_PROVIDER,\\n                    ManageSyncSettings.SEARCH_INDEX_DATA_PROVIDER,\\n                    PersonalizeGoogleServicesSettings.SEARCH_INDEX_DATA_PROVIDER,\\n\"},{\"path\":\"chrome/android/java/src/org/chromium/chrome/browser/autofill/settings/AutofillAndPasswordsFragment.java\",\"old\":\"        // De-Googled build: the sign-in promo card is not shown. Sign-in does not\\n        // function here, so the card only advertises an unavailable feature.\\n\",\"neu\":\"        setupSignInPromo();\\n\"},{\"path\":\"chrome/android/java/src/org/chromium/chrome/browser/autofill/settings/AutofillAndPasswordsFragment.java\",\"old\":\"        // De-Googled build: hide the Google Password Manager row. Its backend is\\n        // the internal Google one, which PasswordManagerBackendSupportHelper\\n        // reports as absent in a public build, so the row would otherwise render\\n        // permanently as \\\"Stopped working on this device\\\" with an error icon.\\n\",\"neu\":\"\"},{\"path\":\"chrome/android/java/src/org/chromium/chrome/browser/autofill/settings/AutofillAndPasswordsFragment.java\",\"old\":\"        passwordsPreference.setVisible(false);\\n\",\"neu\":\"\"},{\"path\":\"chrome/android/java/src/org/chromium/chrome/browser/autofill/settings/AutofillAndPasswordsFragment.java\",\"old\":\"                    // Bare hides the Google Password Manager row, so keep it out of search too.\\n                    indexData.removeEntry(getUniqueId(PREF_PASSWORDS));\\n\\n\",\"neu\":\"\"}]")

def restore(root):
    pending = {}
    for edit in EDITS:
        rel = edit["path"]
        path = root / rel
        if rel not in pending:
            pending[rel] = path.read_text(encoding="utf-8")
        content = pending[rel]
        if "imports" in edit:
            for name in edit["imports"]:
                line = "import " + name + ";\n"
                if line in content:
                    continue
                match = re.search(r"^import [^\n]+;\n", content, re.M)
                if not match:
                    raise SystemExit("No import anchor: " + rel)
                content = content[:match.start()] + line + content[match.start():]
        else:
            old = edit["old"]
            count = content.count(old)
            if count != 1:
                raise SystemExit(f"Account UI: expected exactly one anchor in {rel}, found {count}: {old[:160]!r}")
            content = content.replace(old, edit["neu"], 1)
        pending[rel] = content
    for rel, content in pending.items():
        (root / rel).write_text(content, encoding="utf-8")
    return sorted(pending)


def restore_sync_surfaces(root):
    """Undo Bare's UI-only removals that would hide working Chromium Sync data."""
    edits = [
        (
            "chrome/android/java/src/org/chromium/chrome/browser/recent_tabs/RecentTabsRowAdapter.java",
            """        // Bare has no sync: no tabs from other devices and no sign-in card. Only what was closed
        // on this device is listed, and an empty page says so.
        boolean recentlyClosedGroupIsOnlyHeader = mRecentlyClosedTabsGroup.getChildrenCount() == 1;
        if (recentlyClosedGroupIsOnlyHeader) {
            addGroup(new EmptyStatePromoGroup());
        }
""",
            """        for (ForeignSession session : mRecentTabsManager.getForeignSessions()) {
            if (!mHasForeignDataRecorded) {
                RecordHistogram.recordEnumeratedHistogram(
                        "HistoryPage.OtherDevicesMenu",
                        OtherSessionsActions.HAS_FOREIGN_DATA,
                        OtherSessionsActions.NUM_ENTRIES);
                mHasForeignDataRecorded = true;
            }
            addGroup(new ForeignSessionGroup(session));
        }

        if (mRecentTabsManager.shouldShowPromo()) {
            addGroup(new SigninPromoGroup());
        } else {
            boolean recentlyClosedGroupIsOnlyHeader =
                    mRecentlyClosedTabsGroup.getChildrenCount() == 1;
            if (recentlyClosedGroupIsOnlyHeader) {
                addGroup(new EmptyStatePromoGroup());
            }
        }
""",
        ),
        (
            "chrome/android/java/src/org/chromium/chrome/browser/recent_tabs/RecentTabsRowAdapter.java",
            "R.string.bare_recent_tabs_empty_description",
            "R.string.recent_tabs_sign_in_on_other_devices",
        ),
        (
            "chrome/android/java/src/org/chromium/chrome/browser/tabbed_mode/HistoryItemBuilder.java",
            """                        R.string.menu_recent_tabs,
                        showIcon ? R.drawable.ic_history_24dp : Resources.ID_NULL,""",
            """                        R.string.menu_recent_tabs,
                        showIcon ? R.drawable.devices_black_24dp : Resources.ID_NULL,""",
        ),
        (
            "chrome/browser/ui/android/strings/android_chrome_strings.grd",
            """      <message name="IDS_RECENT_TABS_NO_TABS_EMPTY_STATE" desc="Text appearing on an empty recent tab page that indicates that recently closed tabs will appear here">
        Tabs you close will be listed here
      </message>
      <message name="IDS_BARE_RECENT_TABS_EMPTY_DESCRIPTION" desc="Text on the empty recently closed page. Bare keeps nothing about tabs on other devices.">
        Only tabs closed on this device are listed. Bare does not sync tabs between devices.
      </message>
""",
            """      <message name="IDS_RECENT_TABS_NO_TABS_EMPTY_STATE" desc="Text appearing on an empty recent tab page that indicates that recently closed tabs will appear here">
        You’ll find your recent tabs here
      </message>
""",
        ),
        (
            "chrome/browser/ui/android/strings/android_chrome_strings.grd",
            """      <message name="IDS_RECENT_TABS" desc="Title of the page that shows recently closed tabs. Bare has no sync, so there are no tabs from other devices. [CHAR_LIMIT=20]">
        Recently closed
      </message>
""",
            """      <message name="IDS_RECENT_TABS" desc="Text for button to show 'Recent tabs', i.e. recently closed tabs and tabs that are open on other devices [CHAR_LIMIT=20]">
        Recent tabs
      </message>
""",
        ),
        (
            "chrome/browser/ui/android/strings/android_chrome_strings.grd",
            """      <message name="IDS_MENU_RECENT_TABS" desc="Menu item for opening the page that shows recently closed tabs. Bare has no sync, so there are no tabs from other devices. [CHAR_LIMIT=27]">
        Recently closed
      </message>
""",
            """      <message name="IDS_MENU_RECENT_TABS" desc="Menu item for opening the 'Recent tabs' page that shows recently closed tabs and pages the user has opened on his/her other devices. [CHAR_LIMIT=27]">
        Recent tabs
      </message>
""",
        ),
    ]
    changed = set()
    for rel, old, new in edits:
        path = root / rel
        content = path.read_text(encoding="utf-8")
        if new in content:
            continue
        count = content.count(old)
        if count != 1:
            raise SystemExit(
                f"Sync UI: expected exactly one anchor in {rel}, found {count}: {old[:120]!r}"
            )
        path.write_text(content.replace(old, new, 1), encoding="utf-8")
        changed.add(rel)

    for rel in [
        "chrome/android/junit/src/org/chromium/chrome/browser/recent_tabs/RecentTabsCoordinatorUnitTest.java",
        "chrome/android/junit/src/org/chromium/chrome/browser/recent_tabs/RecentTabsPageUnitTest.java",
    ]:
        path = root / rel
        content = path.read_text(encoding="utf-8")
        updated = content.replace(
            '    @Ignore("Bare has no sync, so there are no tabs from other devices or sign-in card")\n',
            "",
        )
        if updated != content:
            updated = updated.replace("import org.junit.Ignore;\n", "")
            path.write_text(updated, encoding="utf-8")
            changed.add(rel)
    return sorted(set(changed))



def adapt_extension_toolbar(root):
    """Cap visible extension buttons on compact devices without changing pin state."""
    rel = ("chrome/browser/ui/android/toolbar/java/src/org/chromium/chrome/browser/"
           "toolbar/extensions/ExtensionActionListMediator.java")
    path = root / rel
    content = path.read_text(encoding="utf-8")
    anchor = """        // O(N) for removals/no-ops; O(N^2) for reordering/insertions.
"""
    legacy = """        // Vela: keep room for the address bar on phones. Extra pinned actions remain
        // installed and accessible via the extensions menu; do not alter synced pin state.
        int compactWidthDp = mContext.getResources().getConfiguration().screenWidthDp;
        if (compactWidthDp > 0 && compactWidthDp < 600) {
            maxNumberOfItems = Math.min(maxNumberOfItems, 2);
        }

        // O(N) for removals/no-ops; O(N^2) for reordering/insertions.
"""
    new = """        // Vela: cap the number of visible extension buttons on compact devices in both
        // orientations. This only limits the displayed models; pinned IDs and Sync state stay
        // untouched. Count the popped-out action because it is rendered in this same list.
        int smallestWidthDp =
                mContext.getResources().getConfiguration().smallestScreenWidthDp;
        if (smallestWidthDp > 0 && smallestWidthDp < 600) {
            int maxVisibleExtensions = 2;
            boolean hasVisiblePoppedOutAction =
                    mPoppedOutActionId != null
                            && mCanShowPoppedOutAction
                            && allActionIdsSet.contains(mPoppedOutActionId);
            if (hasVisiblePoppedOutAction) {
                maxVisibleExtensions--;
            }
            maxNumberOfItems = Math.min(maxNumberOfItems, maxVisibleExtensions);
        }

        // O(N) for removals/no-ops; O(N^2) for reordering/insertions.
"""
    if new in content:
        return []
    if legacy in content:
        path.write_text(content.replace(legacy, new, 1), encoding="utf-8")
        return [rel]
    if content.count(anchor) != 1 or "int maxNumberOfItems = Integer.MAX_VALUE;" not in content:
        raise SystemExit("Vela compact extension toolbar: expected one pinned-action limit anchor")
    path.write_text(content.replace(anchor, new, 1), encoding="utf-8")
    return [rel]



def ensure_bottom_home_button(root):
    """Enable the mobile bottom toolbar and Home action for existing Vela profiles."""
    edits = [
        (
            "chrome/browser/ui/android/bottombar/java/src/org/chromium/chrome/browser/ui/bottombar/BottomBarConfigUtils.java",
            """    public static boolean isMinimalLayout() {
        if (sMinimalLayout == null) {
            sMinimalLayout =
                    ChromeSharedPreferences.getInstance()
                            .readBoolean(ChromePreferenceKeys.BARE_MINIMAL_LAYOUT, false);
        }
        return sMinimalLayout;
    }
""",
            """    public static boolean isMinimalLayout() {
        // Run before caching the layout: ToolbarPhone can query this before the bottom bar.
        if (!ChromeSharedPreferences.getInstance()
                .readBoolean(VELA_BOTTOM_BAR_HOME_MIGRATION_PREF, false)) {
            ChromeSharedPreferences.getInstance()
                    .writeBoolean(ChromePreferenceKeys.BOTTOM_BAR_ENABLED, true);
            ChromeSharedPreferences.getInstance()
                    .writeBoolean(ChromePreferenceKeys.BARE_MINIMAL_LAYOUT, false);
            ChromeSharedPreferences.getInstance()
                    .writeBoolean(VELA_BOTTOM_BAR_HOME_MIGRATION_PREF, true);
        }
        if (sMinimalLayout == null) {
            sMinimalLayout =
                    ChromeSharedPreferences.getInstance()
                            .readBoolean(ChromePreferenceKeys.BARE_MINIMAL_LAYOUT, false);
        }
        return sMinimalLayout;
    }
""",
        ),
        (
            "chrome/browser/ui/android/bottombar/java/src/org/chromium/chrome/browser/ui/bottombar/BottomBarConfigUtils.java",
            """    public static boolean isBottomBarEnabled(Context context) {
        return isBottomBarEligible(context) && isBottomBarUserEnabled();
    }
""",
            """    private static final String VELA_BOTTOM_BAR_HOME_MIGRATION_PREF =
            "vela_bottom_bar_home_migrated_v1";

    public static boolean isBottomBarEnabled(Context context) {
        // One-time migration: Vela now exposes its mobile navigation at the bottom.
        // Preserve the user's ability to change this setting after the migration.
        if (!ChromeSharedPreferences.getInstance()
                .readBoolean(VELA_BOTTOM_BAR_HOME_MIGRATION_PREF, false)) {
            ChromeSharedPreferences.getInstance()
                    .writeBoolean(ChromePreferenceKeys.BOTTOM_BAR_ENABLED, true);
            ChromeSharedPreferences.getInstance()
                    .writeBoolean(ChromePreferenceKeys.BARE_MINIMAL_LAYOUT, false);
            ChromeSharedPreferences.getInstance()
                    .writeBoolean(VELA_BOTTOM_BAR_HOME_MIGRATION_PREF, true);
        }
        return isBottomBarEligible(context) && isBottomBarUserEnabled();
    }
""",
        ),
        (
            "chrome/android/java/src/org/chromium/chrome/browser/homepage/HomepageManager.java",
            """    private HomepageManager() {
        mSharedPreferencesManager = ChromeSharedPreferences.getInstance();
        mHomepageStateListeners = new ObserverList<>();
""",
            """    private static final String VELA_HOME_BUTTON_MIGRATION_PREF =
            "vela_home_button_migrated_v1";

    private HomepageManager() {
        mSharedPreferencesManager = ChromeSharedPreferences.getInstance();
        // Make the bottom-bar Home action usable on profiles created by earlier Vela builds.
        // This runs once; the user can disable the homepage again from Settings afterwards.
        if (!mSharedPreferencesManager.readBoolean(
                VELA_HOME_BUTTON_MIGRATION_PREF, false)) {
            mSharedPreferencesManager.writeBoolean(ChromePreferenceKeys.HOMEPAGE_ENABLED, true);
            mSharedPreferencesManager.writeBoolean(VELA_HOME_BUTTON_MIGRATION_PREF, true);
        }
        mHomepageStateListeners = new ObserverList<>();
""",
        ),
    ]
    changed = []
    for rel, old, new in edits:
        path = root / rel
        content = path.read_text(encoding="utf-8")
        if new in content:
            continue
        count = content.count(old)
        if count != 1:
            raise SystemExit(
                f"Bottom Home button: expected exactly one anchor in {rel}, found {count}"
            )
        path.write_text(content.replace(old, new, 1), encoding="utf-8")
        changed.append(rel)
    return sorted(set(changed))

def ensure_visible_home_action(root):
    """Assign Home in the resolved bar, even when an older profile chose other actions."""
    rel = (
        "chrome/browser/ui/android/bottombar/java/src/org/chromium/chrome/browser/ui/"
        "bottombar/BareToolbarLayout.java"
    )
    path = root / rel
    content = path.read_text(encoding="utf-8")
    old = """        return resolved;
    }
"""
    new = """        // Vela: keep Home available even on an upgraded/customized five-slot bar.
        // Preserve the sidebar, new tab, tab switcher and menu. If neither configurable
        // slot already holds Home, use the secondary slot (normally Incognito).
        boolean hasHome = false;
        for (int action : resolved) {
            if (action == ActionId.HOME_BUTTON) hasHome = true;
        }
        if (!hasHome) resolved[BareToolbarSlot.EXTRA] = ActionId.HOME_BUTTON;
        return resolved;
    }
"""
    if new in content:
        return []
    if content.count(old) != 1:
        raise SystemExit("Vela Home placement: expected one resolved-layout return")
    path.write_text(content.replace(old, new, 1), encoding="utf-8")
    return [rel]


if __name__ == "__main__":
    root = Path(sys.argv[1]).resolve()
    changed = sorted(
        set(
            restore(root)
            + restore_sync_surfaces(root)
            + adapt_extension_toolbar(root)
            + ensure_bottom_home_button(root)
            + ensure_visible_home_action(root)
        )
    )
    Path(sys.argv[2]).write_text("\n".join(changed) + "\n", encoding="utf-8")
    print(
        f"Restored Google sign-in, Sync, cross-device tabs and the bottom Home button "
        f"in {len(changed)} source files."
    )
