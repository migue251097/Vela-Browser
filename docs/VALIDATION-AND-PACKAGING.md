# Vela: validation, signing and packaging

The lightweight MicroG port workflow validates the pinned source overlays and the compact extension toolbar. Run its separate Trusted Vault Java job only when the Java adapter changes. Those checks are not proof of Google authorization, identity recovery or device Sync.

The resumable APK workflow is manual on this branch:

- **signing-check** (default): checks the persistent keystore, its alias and the ability to use its private key. It reports only the certificate fingerprint and never checks out or compiles Chromium.
- **package**: use only once signing is set up and the source checks have passed. It rechecks signing and refuses to compile without a usable incremental tree. Continuation keeps the same mode and refuses a changed branch head. The artifact is a development APK; the workflow checks the Vela package name, ARM64, signing certificate and the bundled uBlock files before uploading it. A passing build is not a Sync certification.

Set up the persistent keystore using [the signing guide](ANDROID_SIGNING.md). Never upload the keystore or its password as a Git file or build artifact. The old temporary signer cannot be replaced with a new one for an in-place update of the APK it signed. Do not uninstall an existing copy without preserving its local data.

## Device acceptance (Galaxy A33, separate test account)

1. Use only a supported provider and a test account authorized to access the service. Keep the existing Vela installation and account intact until migration is understood. Do not reset the account's keys to clear a warning.
2. With fabricated test data, verify that a new bookmark travels both ways, then check history and other-device tabs. Verify any encrypted test credential separately; never log it or the keys.
3. For a recovery test, cancellation or denial must not clear the warning; opening the dialog or a provider returning success without keys does not count. After valid recovery, verify that the fabricated credential is actually available and remains available after reopening Vela.
4. Check the toolbar on the phone: at most two pinned extension icons on compact screens; additional extensions remain available in the menu. Check uBlock and normal navigation.

MicroG-RE can request existing key material and launch a recovery UI, but several recovery and consent operations are placeholders. CI should not interpret their success codes as recovery, and must never send real accounts or data to a simulated provider.
