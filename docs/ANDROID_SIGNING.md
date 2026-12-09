# Persistent Android signing key

Vela's Android package is org.velabrowser.android. Android only permits an in-place APK update when the signing certificate matches the installed app. The previous CI workflow generated a random keystore for each run; that key was not retained, so those APKs cannot be updated by a later build signed with a different key.

Before the next APK build, create one long-lived keystore and add it to the repository's **Settings → Secrets and variables → Actions**. Do not commit the keystore or its passwords to Git.

## 1. Generate the keystore on Windows

Run this once in PowerShell (the JDK 21 installation already provides keytool):

    keytool -genkeypair -v -keystore .\vela-signing.jks -storetype JKS -alias vela -keyalg RSA -keysize 3072 -validity 10000 -dname "CN=Vela Browser"

Set a strong keystore password when prompted. For the key password, press Enter to reuse the same password. Keep the file and password in a secure backup. Do not regenerate this key for later builds.

You can inspect the certificate fingerprint with:

    keytool -list -v -keystore .\vela-signing.jks -alias vela

## 2. Add these four repository Actions secrets

Encode the keystore and copy the Base64 text:

    [Convert]::ToBase64String([IO.File]::ReadAllBytes(".\vela-signing.jks")) | Set-Clipboard

Create these secrets in GitHub:

- **VELA_SIGNING_KEYSTORE_B64** — the Base64 text copied above.
- **VELA_SIGNING_STORE_PASSWORD** — the keystore password.
- **VELA_SIGNING_KEY_ALIAS** — vela.
- **VELA_SIGNING_KEY_PASSWORD** — the key password (same as the store password if you followed the instructions).

The build workflow validates these secrets before starting Chromium compilation. It will not generate a temporary signing key.

## Important migration limitation

The APK from GitHub Actions run 21 was signed with a one-run temporary key. If that exact APK is installed, a new APK signed with this persistent key cannot update it in place. Do not uninstall Vela until its local browser data has been backed up. The first transition to the persistent key requires a one-time reinstall; subsequent builds can update normally as long as this keystore is retained.
