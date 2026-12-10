// Copyright 2026 The Chromium Authors
// Use of this source code is governed by a BSD-style license that can be
// found in the LICENSE file.

package org.chromium.components.trusted_vault;

import android.app.PendingIntent;
import android.content.ComponentName;
import android.content.Context;
import android.content.Intent;
import android.content.ServiceConnection;
import android.content.pm.PackageManager;
import android.os.Binder;
import android.os.Bundle;
import android.os.Handler;
import android.os.IBinder;
import android.os.IInterface;
import android.os.Looper;
import android.os.Parcel;
import android.os.Parcelable;
import android.os.RemoteException;

import com.google.android.gms.common.api.Status;
import com.google.android.gms.common.internal.safeparcel.SafeParcelReader;
import com.google.android.gms.common.internal.safeparcel.SafeParcelWriter;

import org.chromium.base.ContextUtils;
import org.chromium.base.Log;
import org.chromium.base.Promise;
import org.chromium.base.ThreadUtils;
import org.chromium.base.task.PostTask;
import org.chromium.base.task.TaskTraits;
import org.chromium.build.annotations.NullMarked;
import org.chromium.build.annotations.Nullable;
import org.chromium.components.signin.base.CoreAccountInfo;

import java.util.ArrayList;
import java.util.Collections;
import java.util.Comparator;
import java.util.List;
import java.util.UUID;
import java.util.concurrent.atomic.AtomicBoolean;

/**
 * Trusted Vault bridge for MicroG-RE/ReVanced GmsCore.
 *
 * <p>The Folsom service is used for real key retrieval and its PendingIntent-based recovery UI.
 * It does not mark verification as successful when GmsCore returns an error. Recovery-method
 * enrollment and opt-in are intentionally left unsupported until the corresponding Folsom
 * operations are implemented by the installed GmsCore.
 */
@NullMarked
final class MicroGTrustedVaultBackend implements TrustedVaultClient.Backend {
    private static final String TAG = "VelaTrustedVault";
    private static final int FOLSOM_SERVICE_ID = 172;
    private static final String SECURITY_DOMAIN = "chromesync";
    private static final String FOLSOM_DESCRIPTOR =
            "com.google.android.gms.auth.folsom.internal.IKeyRetrievalService";
    private static final String GMS_SERVICE_BROKER_DESCRIPTOR =
            "com.google.android.gms.common.internal.IGmsServiceBroker";
    private static final String GMS_CALLBACKS_DESCRIPTOR =
            "com.google.android.gms.common.internal.IGmsCallbacks";
    private static final int TRANSACTION_GET_GMS_SERVICE =
            IBinder.FIRST_CALL_TRANSACTION + 45;
    private static final String KEY_SECURITY_DOMAIN = "SECURITY_DOMAIN";
    private static final String KEY_SESSION_ID = "SESSION_ID";
    private static final String KEY_OFFER_RESET = "OFFER_RESET";
    private static final int UX_FLOW_KEY_RETRIEVAL = 1;
    private static final long CONNECTION_TIMEOUT_MS = 60_000;

    // AIDL method IDs are explicit in IKeyRetrievalService.aidl. Binder reserves code 1.
    private static final int TRANSACTION_MARK_LOCAL_KEYS_AS_STALE =
            IBinder.FIRST_CALL_TRANSACTION + 3;
    private static final int TRANSACTION_GET_KEY_MATERIAL = IBinder.FIRST_CALL_TRANSACTION + 4;
    private static final int TRANSACTION_START_UX_FLOW = IBinder.FIRST_CALL_TRANSACTION + 11;

    private final Context mContext = ContextUtils.getApplicationContext();

    @Override
    public Promise<List<byte[]>> fetchKeys(CoreAccountInfo accountInfo) {
        ThreadUtils.assertOnUiThread();
        String email = accountInfo.getEmail();
        return callFolsom(
                (service, callback) -> {
                    SharedKeyCallbackBinder binder =
                            new SharedKeyCallbackBinder(
                                    (status, sharedKeys) -> {
                                        if (status == null || !status.isSuccess()
                                                || sharedKeys == null) {
                                            Log.w(TAG, "Folsom getKeyMaterial returned status="
                                                    + (status == null ? "null" : status.getStatusCode())
                                                    + ", sharedKeys="
                                                    + (sharedKeys == null ? "null" : sharedKeys.length));
                                            callback.onSuccess(Collections.emptyList());
                                            return;
                                        }
                                        Log.i(TAG, "Folsom getKeyMaterial returned "
                                                + sharedKeys.length + " shared keys");

                                        List<SharedKeyData> ordered = new ArrayList<>();
                                        for (SharedKeyData key : sharedKeys) {
                                            if (key != null
                                                    && key.keyVersion > 0
                                                    && key.keyMaterial != null
                                                    && key.keyMaterial.length > 0) {
                                                ordered.add(key);
                                            }
                                        }
                                        ordered.sort(Comparator.comparingInt(key -> key.keyVersion));

                                        List<byte[]> result = new ArrayList<>(ordered.size());
                                        for (SharedKeyData key : ordered) {
                                            result.add(key.keyMaterial.clone());
                                        }
                                        callback.onSuccess(Collections.unmodifiableList(result));
                                    },
                                    callback::onFailure);
                    transact(
                            service,
                            TRANSACTION_GET_KEY_MATERIAL,
                            email,
                            null,
                            binder);
                },
                Promise::reject);
    }

    @Override
    public Promise<PendingIntent> createKeyRetrievalIntent(CoreAccountInfo accountInfo) {
        ThreadUtils.assertOnUiThread();
        String email = accountInfo.getEmail();
        return callFolsom(
                (service, callback) -> {
                    KeyRetrievalCallbackBinder binder =
                            new KeyRetrievalCallbackBinder(
                                    status -> {
                                        @Nullable PendingIntent pendingIntent =
                                                status == null ? null : status.getResolution();
                                        if (pendingIntent == null) {
                                            Log.w(TAG, "Folsom startUxFlow returned no recovery "
                                                    + "PendingIntent; status="
                                                    + (status == null ? "null" : status.getStatusCode()));
                                            callback.onFailure();
                                        } else {
                                            Log.i(TAG, "Folsom startUxFlow returned a key-retrieval "
                                                    + "PendingIntent");
                                            callback.onSuccess(pendingIntent);
                                        }
                                    },
                                    callback::onFailure);
                    transact(
                            service,
                            TRANSACTION_START_UX_FLOW,
                            email,
                            UX_FLOW_KEY_RETRIEVAL,
                            binder);
                },
                Promise::reject);
    }

    @Override
    public Promise<Boolean> markLocalKeysAsStale(CoreAccountInfo accountInfo) {
        ThreadUtils.assertOnUiThread();
        String email = accountInfo.getEmail();
        return callFolsom(
                (service, callback) -> {
                    KeyRetrievalCallbackBinder binder =
                            new KeyRetrievalCallbackBinder(
                                    status -> {
                                        if (status != null && status.isSuccess()) {
                                            callback.onSuccess(true);
                                        } else {
                                            callback.onFailure();
                                        }
                                    },
                                    callback::onFailure);
                    transact(
                            service,
                            TRANSACTION_MARK_LOCAL_KEYS_AS_STALE,
                            email,
                            null,
                            binder);
                },
                Promise::reject);
    }

    @Override
    public Promise<Boolean> getIsRecoverabilityDegraded(CoreAccountInfo accountInfo) {
        ThreadUtils.assertOnUiThread();
        // MicroG-RE currently does not expose the TrustedVault recoverability state in a form
        // equivalent to Chromium's boolean contract. Do not invent a degraded state.
        return Promise.fulfilled(false);
    }

    @Override
    public Promise<Void> addTrustedRecoveryMethod(
            CoreAccountInfo accountInfo, byte[] publicKey, int methodTypeHint) {
        ThreadUtils.assertOnUiThread();
        return Promise.rejected();
    }

    @Override
    public Promise<PendingIntent> createRecoverabilityDegradedIntent(CoreAccountInfo accountInfo) {
        ThreadUtils.assertOnUiThread();
        return Promise.rejected();
    }

    @Override
    public Promise<PendingIntent> createOptInIntent(CoreAccountInfo accountInfo) {
        ThreadUtils.assertOnUiThread();
        return Promise.rejected();
    }

    private <T> Promise<T> callFolsom(
            FolsomOperation<T> operation, FailureHandler<T> failureHandler) {
        ThreadUtils.assertOnUiThread();
        Promise<T> promise = new Promise<>();
        FolsomServiceConnection<T> connection =
                new FolsomServiceConnection<>(mContext, operation, promise, failureHandler);
        connection.bind();
        return promise;
    }

    private interface FolsomOperation<T> {
        void execute(IBinder service, ResultCallback<T> callback) throws RemoteException;
    }

    private interface ResultCallback<T> {
        void onSuccess(T value);
        void onFailure();
    }

    private interface FailureHandler<T> {
        void onFailure(Promise<T> promise);
    }

    private static final class FolsomServiceConnection<T> implements ServiceConnection {
        private final Context mContext;
        private final FolsomOperation<T> mOperation;
        private final Promise<T> mPromise;
        private final FailureHandler<T> mFailureHandler;
        private final Handler mHandler = new Handler(Looper.getMainLooper());
        private final AtomicBoolean mCompleted = new AtomicBoolean();
        private final AtomicBoolean mServiceReady = new AtomicBoolean();
        private final Runnable mTimeout = this::fail;
        private @Nullable GmsCallbacksBinder mGmsCallbacks;
        private boolean mBound;

        FolsomServiceConnection(
                Context context,
                FolsomOperation<T> operation,
                Promise<T> promise,
                FailureHandler<T> failureHandler) {
            mContext = context;
            mOperation = operation;
            mPromise = promise;
            mFailureHandler = failureHandler;
        }

        void bind() {
            ThreadUtils.assertOnUiThread();
            try {
                Intent intent = findFolsomServiceIntent(mContext);
                if (intent == null) {
                    Log.w(TAG, "No compatible Folsom key-retrieval service was found");
                    fail();
                    return;
                }
                mBound = mContext.bindService(intent, this, Context.BIND_AUTO_CREATE);
                if (!mBound) {
                    Log.w(TAG, "Binding to the Folsom key-retrieval service failed");
                    fail();
                    return;
                }
                mHandler.postDelayed(mTimeout, CONNECTION_TIMEOUT_MS);
            } catch (RuntimeException e) {
                Log.w(TAG, "Unable to discover or bind the Folsom service", e);
                fail();
            }
        }

        @Override
        public void onServiceConnected(ComponentName name, IBinder brokerBinder) {
            // ServiceConnection runs on Android's main thread. Never block it on Binder IPC.
            PostTask.postTask(TaskTraits.USER_VISIBLE_MAY_BLOCK,
                    () -> requestFolsomService(brokerBinder));
        }

        private void requestFolsomService(IBinder brokerBinder) {
            if (mCompleted.get()) return;
            try {
                Bundle extras = new Bundle();
                extras.putString(KEY_SECURITY_DOMAIN, SECURITY_DOMAIN);
                extras.putString(KEY_SESSION_ID, UUID.randomUUID().toString());
                extras.putBoolean(KEY_OFFER_RESET, false);

                // Use the public SafeParcelWriter API for the documented service-request
                // field layout. The bundled Play Services AAR's constructor is package-private.
                // Keep the actual caller package and leave account and authorization checks
                // to the service provider.
                GmsCallbacksBinder callbacks = new GmsCallbacksBinder();
                mGmsCallbacks = callbacks;

                Parcel data = Parcel.obtain();
                Parcel reply = Parcel.obtain();
                try {
                    data.writeInterfaceToken(GMS_SERVICE_BROKER_DESCRIPTOR);
                    data.writeStrongBinder(callbacks);
                    data.writeInt(1);
                    writeServiceRequest(data, mContext.getPackageName(), extras);
                    if (!brokerBinder.transact(
                            TRANSACTION_GET_GMS_SERVICE, data, reply, 0)) {
                        throw new RemoteException("GMS service broker rejected getService");
                    }
                    reply.readException();
                } finally {
                    data.recycle();
                    reply.recycle();
                }
            } catch (RemoteException | RuntimeException e) {
                Log.w(TAG, "Requesting the Folsom service failed", e);
                fail();
            }
        }

        private void onServiceReady(int statusCode, @Nullable IBinder service) {
            if (!mServiceReady.compareAndSet(false, true)) return;
            if (statusCode != 0 || service == null || mCompleted.get()) {
                Log.w(TAG, "Folsom service broker rejected the request; status=" + statusCode
                        + ", service=" + (service != null));
                fail();
                return;
            }
            Log.i(TAG, "Folsom key-retrieval service connected");
            // Do not run nested synchronous IPC from a Binder callback.
            PostTask.postTask(TaskTraits.USER_VISIBLE_MAY_BLOCK,
                    () -> executeFolsomOperation(service));
        }

        private void executeFolsomOperation(IBinder service) {
            if (mCompleted.get()) return;
            try {
                mOperation.execute(
                        service,
                        new ResultCallback<T>() {
                            @Override
                            public void onSuccess(T value) {
                                complete(value);
                            }

                            @Override
                            public void onFailure() {
                                fail();
                            }
                        });
            } catch (RemoteException | RuntimeException e) {
                Log.w(TAG, "Calling the Folsom service failed", e);
                fail();
            }
        }

        private final class GmsCallbacksBinder extends Binder {
            @Override
            protected boolean onTransact(
                    int code, Parcel data, @Nullable Parcel reply, int flags)
                    throws RemoteException {
                if (code == IBinder.INTERFACE_TRANSACTION) {
                    if (reply != null) reply.writeString(GMS_CALLBACKS_DESCRIPTOR);
                    return true;
                }

                switch (code) {
                    case IBinder.FIRST_CALL_TRANSACTION: {
                        data.enforceInterface(GMS_CALLBACKS_DESCRIPTOR);
                        int statusCode = data.readInt();
                        IBinder service = data.readStrongBinder();
                        if (data.readInt() != 0) data.setDataPosition(data.dataSize());
                        if (reply != null) reply.writeNoException();
                        onServiceReady(statusCode, service);
                        return true;
                    }
                    case IBinder.FIRST_CALL_TRANSACTION + 1: {
                        data.enforceInterface(GMS_CALLBACKS_DESCRIPTOR);
                        int statusCode = data.readInt();
                        if (data.readInt() != 0) data.setDataPosition(data.dataSize());
                        if (reply != null) reply.writeNoException();
                        if (statusCode != 0) fail();
                        return true;
                    }
                    case IBinder.FIRST_CALL_TRANSACTION + 2: {
                        data.enforceInterface(GMS_CALLBACKS_DESCRIPTOR);
                        int statusCode = data.readInt();
                        IBinder service = data.readStrongBinder();
                        // ConnectionInfo is not shipped in Chromium's Play Services AAR.
                        // supportsConnectionInfo is false in GetServiceRequest, but safely
                        // ignore the optional trailing Parcelable if a provider sends it.
                        if (data.dataAvail() > 0) data.setDataPosition(data.dataSize());
                        if (reply != null) reply.writeNoException();
                        onServiceReady(statusCode, service);
                        return true;
                    }
                    default:
                        return super.onTransact(code, data, reply, flags);
                }
            }
        }

        @Override
        public void onServiceDisconnected(ComponentName name) {
            fail();
        }

        @Override
        public void onBindingDied(ComponentName name) {
            fail();
        }

        @Override
        public void onNullBinding(ComponentName name) {
            fail();
        }

        private void complete(T value) {
            if (!mCompleted.compareAndSet(false, true)) return;
            mHandler.removeCallbacks(mTimeout);
            ThreadUtils.postOnUiThread(
                    () -> {
                        unbindIfNeeded();
                        mPromise.fulfill(value);
                    });
        }

        private void fail() {
            if (!mCompleted.compareAndSet(false, true)) return;
            mHandler.removeCallbacks(mTimeout);
            ThreadUtils.postOnUiThread(
                    () -> {
                        unbindIfNeeded();
                        mFailureHandler.onFailure(mPromise);
                    });
        }

        private void unbindIfNeeded() {
            if (!mBound) return;
            try {
                mContext.unbindService(this);
            } catch (IllegalArgumentException e) {
                Log.w(TAG, "Folsom service was already unbound", e);
            }
            mBound = false;
        }
    }

    private static void writeServiceRequest(Parcel dest, String packageName, Bundle extras) {
        int header = SafeParcelWriter.beginObjectHeader(dest);
        SafeParcelWriter.writeInt(dest, 1, 6); // protocol version
        SafeParcelWriter.writeInt(dest, 2, FOLSOM_SERVICE_ID);
        SafeParcelWriter.writeInt(dest, 3, 0); // client GMS version (unchanged)
        SafeParcelWriter.writeString(dest, 4, packageName, false);
        SafeParcelWriter.writeBundle(dest, 7, extras, false);
        SafeParcelWriter.writeBoolean(dest, 12, false); // connection info not requested
        SafeParcelWriter.writeInt(dest, 13, 0);
        SafeParcelWriter.writeBoolean(dest, 14, false);
        SafeParcelWriter.finishObjectHeader(dest, header);
    }

    private static @Nullable Intent findFolsomServiceIntent(Context context) {
        PackageManager packageManager = context.getPackageManager();
        String[][] candidates = {
            {
                "app.revanced.android.gms",
                // MicroG-RE 7.6.0 declares ${basePackageName}.android.gms.auth...
                "app.revanced.android.gms.auth.key.retrieval.service.START",
                "app.revanced.android.android.gms.auth.key.retrieval.service.START",
                "app.revanced.android.gms.android.gms.auth.key.retrieval.service.START",
                "com.google.android.gms.auth.key.retrieval.service.START"
            },
            {
                "org.microg.gms",
                "org.microg.android.gms.auth.key.retrieval.service.START",
                "org.microg.gms.android.gms.auth.key.retrieval.service.START",
                "com.google.android.gms.auth.key.retrieval.service.START"
            },
            {
                "com.google.android.gms",
                "com.google.android.gms.auth.key.retrieval.service.START"
            }
        };

        for (String[] candidate : candidates) {
            String packageName = candidate[0];
            try {
                packageManager.getPackageInfo(packageName, 0);
            } catch (PackageManager.NameNotFoundException e) {
                continue;
            }
            for (int i = 1; i < candidate.length; i++) {
                Intent intent = new Intent(candidate[i]).setPackage(packageName);
                try {
                    if (packageManager.resolveService(intent, 0) != null) {
                        Log.i(TAG, "Found Folsom provider " + packageName
                                + " using action " + candidate[i]);
                        return intent;
                    }
                } catch (SecurityException e) {
                    Log.w(TAG, "Unable to query Folsom service in " + packageName, e);
                }
            }
        }
        return null;
    }

    private static void transact(
            IBinder service,
            int transaction,
            String accountName,
            @Nullable Integer uxFlowType,
            IBinder callback) throws RemoteException {
        Parcel data = Parcel.obtain();
        Parcel reply = Parcel.obtain();
        try {
            data.writeInterfaceToken(FOLSOM_DESCRIPTOR);
            data.writeStrongBinder(callback);
            data.writeString(accountName);
            if (uxFlowType != null) data.writeInt(uxFlowType);
            // ApiMetadata is nullable in the Folsom AIDL contract. The service does not require it.
            data.writeInt(0);
            if (!service.transact(transaction, data, reply, 0)) {
                throw new RemoteException("Folsom transaction " + transaction + " was rejected");
            }
            reply.readException();
        } finally {
            data.recycle();
            reply.recycle();
        }
    }

    private abstract static class CallbackBinder extends Binder implements IInterface {
        private final String mDescriptor;

        CallbackBinder(String descriptor) {
            mDescriptor = descriptor;
            attachInterface(this, descriptor);
        }

        @Override
        public IBinder asBinder() {
            return this;
        }

        @Override
        protected boolean onTransact(
                int code, Parcel data, @Nullable Parcel reply, int flags) throws RemoteException {
            if (code == IBinder.INTERFACE_TRANSACTION) {
                if (reply != null) reply.writeString(mDescriptor);
                return true;
            }
            return super.onTransact(code, data, reply, flags);
        }

        String getDescriptor() {
            return mDescriptor;
        }
    }

    private interface SharedKeyResultCallback {
        void onResult(@Nullable Status status, @Nullable SharedKeyData[] sharedKeys);
    }

    private static final class SharedKeyCallbackBinder extends CallbackBinder {
        private static final String DESCRIPTOR =
                "com.google.android.gms.auth.folsom.internal.ISharedKeyCallback";
        private final SharedKeyResultCallback mCallback;

        SharedKeyCallbackBinder(SharedKeyResultCallback callback, Runnable onFailure) {
            super(DESCRIPTOR);
            mCallback = callback;
            mOnFailure = onFailure;
        }

        private final Runnable mOnFailure;

        @Override
        protected boolean onTransact(
                int code, Parcel data, @Nullable Parcel reply, int flags) throws RemoteException {
            if (code != IBinder.FIRST_CALL_TRANSACTION) {
                return super.onTransact(code, data, reply, flags);
            }
            data.enforceInterface(getDescriptor());
            @Nullable Status status;
            @Nullable SharedKeyData[] keys;
            try {
                status = data.readInt() == 0 ? null : Status.CREATOR.createFromParcel(data);
                keys = data.createTypedArray(SharedKeyData.CREATOR);
            } catch (RuntimeException e) {
                Log.w(TAG, "Could not decode Folsom shared keys", e);
                if (reply != null) reply.writeNoException();
                mOnFailure.run();
                return true;
            }
            if (reply != null) reply.writeNoException();
            try {
                mCallback.onResult(status, keys);
            } catch (RuntimeException e) {
                Log.w(TAG, "Could not handle Folsom shared keys", e);
                mOnFailure.run();
            }
            return true;
        }
    }

    private interface StatusResultCallback {
        void onResult(@Nullable Status status);
    }

    private static final class KeyRetrievalCallbackBinder extends CallbackBinder {
        private static final String DESCRIPTOR =
                "com.google.android.gms.auth.folsom.internal.IKeyRetrievalCallback";
        private final StatusResultCallback mCallback;

        KeyRetrievalCallbackBinder(StatusResultCallback callback, Runnable onFailure) {
            super(DESCRIPTOR);
            mCallback = callback;
            mOnFailure = onFailure;
        }

        private final Runnable mOnFailure;

        @Override
        protected boolean onTransact(
                int code, Parcel data, @Nullable Parcel reply, int flags) throws RemoteException {
            if (code != IBinder.FIRST_CALL_TRANSACTION) {
                return super.onTransact(code, data, reply, flags);
            }
            data.enforceInterface(getDescriptor());
            @Nullable Status status;
            try {
                status = data.readInt() == 0 ? null : Status.CREATOR.createFromParcel(data);
            } catch (RuntimeException e) {
                Log.w(TAG, "Could not decode Folsom status", e);
                if (reply != null) reply.writeNoException();
                mOnFailure.run();
                return true;
            }
            if (reply != null) reply.writeNoException();
            try {
                mCallback.onResult(status);
            } catch (RuntimeException e) {
                Log.w(TAG, "Could not handle Folsom status", e);
                mOnFailure.run();
            }
            return true;
        }
    }

    private static final class SharedKeyData implements Parcelable {
        static final Parcelable.Creator<SharedKeyData> CREATOR =
                new Parcelable.Creator<>() {
                    @Override
                    public SharedKeyData createFromParcel(Parcel source) {
                        int end = SafeParcelReader.validateObjectHeader(source);
                        int keyVersion = 0;
                        @Nullable byte[] keyMaterial = null;
                        while (source.dataPosition() < end) {
                            int header = source.readInt();
                            switch (SafeParcelReader.getFieldId(header)) {
                                case 1:
                                    keyVersion = SafeParcelReader.readInt(source, header);
                                    break;
                                case 2:
                                    keyMaterial = SafeParcelReader.createByteArray(source, header);
                                    break;
                                default:
                                    SafeParcelReader.skipUnknownField(source, header);
                            }
                        }
                        SafeParcelReader.ensureAtEnd(source, end);
                        return new SharedKeyData(keyVersion, keyMaterial);
                    }

                    @Override
                    public SharedKeyData[] newArray(int size) {
                        return new SharedKeyData[size];
                    }
                };

        final int keyVersion;
        final @Nullable byte[] keyMaterial;

        SharedKeyData(int keyVersion, @Nullable byte[] keyMaterial) {
            this.keyVersion = keyVersion;
            this.keyMaterial = keyMaterial;
        }

        @Override
        public void writeToParcel(Parcel dest, int flags) {
            int header = SafeParcelWriter.beginObjectHeader(dest);
            SafeParcelWriter.writeInt(dest, 1, keyVersion);
            SafeParcelWriter.writeByteArray(dest, 2, keyMaterial, false);
            SafeParcelWriter.finishObjectHeader(dest, header);
        }

        @Override
        public int describeContents() {
            return 0;
        }
    }
}
