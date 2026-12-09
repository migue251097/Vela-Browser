// Copyright 2026 The Chromium Authors
// Use of this source code is governed by a BSD-style license that can be
// found in the LICENSE file.

package org.chromium.components.trusted_vault;

import org.chromium.build.annotations.NullMarked;
import org.chromium.build.annotations.ServiceImpl;

/** Supplies the MicroG Folsom backend only for Chrome Sync's security domain. */
@ServiceImpl(TrustedVaultClient.BackendFactory.class)
@NullMarked
public final class MicroGTrustedVaultBackendFactory implements TrustedVaultClient.BackendFactory {
    @Override
    public TrustedVaultClient.Backend createBackend(@SecurityDomainId int securityDomainId) {
        if (securityDomainId != SecurityDomainId.CHROME_SYNC) {
            return new TrustedVaultClient.EmptyBackend();
        }
        return new MicroGTrustedVaultBackend();
    }
}
