# MicroG Sync port

The account/token implementation is adapted from:

- Repository: https://github.com/halsbox/bare-browser-microg
- Source patches: `0130-Add-MicroG-account-and-token-support.patch` and `0131-Keep-MicroG-accounts-signed-in-after-restart.patch`
- License: BSD-3-Clause (see that repository's LICENSE file).

Vela's port changes the Gaia ID fallback so a synthetic ID is not persisted as if it were Google's real Gaia ID, uses Android's JSON parser for userinfo responses, and adapts the account reconciliation code to Chromium 158's `AccountInfo` API. It also restores the GCM invalidation components removed by Bare 2.0.10.

This is an experimental compatibility port, not an endorsement by Google, Chromium, MicroG, or ReVanced. The implementation must be compiled and tested on the target Android device before it can be called functional.
