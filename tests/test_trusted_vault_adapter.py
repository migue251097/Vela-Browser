from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[1]
BACKEND = ROOT / "patches" / "microg" / "MicroGTrustedVaultBackend.java"


class TrustedVaultAdapterSourceTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.source = BACKEND.read_text(encoding="utf-8")

    def test_uses_folsom_chrome_sync_domain_and_service_id(self):
        self.assertIn("FOLSOM_SERVICE_ID = 172", self.source)
        self.assertIn('SECURITY_DOMAIN = "chromesync"', self.source)
        self.assertIn("TRANSACTION_GET_KEY_MATERIAL", self.source)
        self.assertIn("TRANSACTION_MARK_LOCAL_KEYS_AS_STALE", self.source)
        self.assertIn("TRANSACTION_START_UX_FLOW", self.source)

    def test_resolves_morphe_microg_re_and_legacy_folsom_actions(self):
        self.assertIn('"app.revanced.android.gms.auth.key.retrieval.service.START"', self.source)
        self.assertIn('"com.google.android.gms.auth.key.retrieval.service.START"', self.source)
        self.assertIn("new Intent(candidate[i]).setPackage(packageName)", self.source)

    def test_uses_microg_re_folsom_bundle_keys(self):
        self.assertIn('KEY_SECURITY_DOMAIN = "SECURITY_DOMAIN"', self.source)
        self.assertIn('KEY_SESSION_ID = "SESSION_ID"', self.source)
        self.assertIn('KEY_OFFER_RESET = "OFFER_RESET"', self.source)
        self.assertNotIn('KEY_SECURITY_DOMAIN = "securityDomain"', self.source)
        self.assertNotIn('KEY_SESSION_ID = "sessionId"', self.source)
        self.assertNotIn('KEY_OFFER_RESET = "offerReset"', self.source)

    def test_logs_key_retrieval_results_without_account_data(self):
        self.assertIn("Folsom getKeyMaterial returned", self.source)
        self.assertIn("Folsom startUxFlow returned", self.source)
        self.assertIn("Folsom key-retrieval service connected", self.source)

    def test_uses_stable_gms_service_broker_aidl_transaction(self):
        self.assertIn("GMS_SERVICE_BROKER_DESCRIPTOR", self.source)
        self.assertIn("GMS_CALLBACKS_DESCRIPTOR", self.source)
        self.assertIn("IBinder.FIRST_CALL_TRANSACTION + 45", self.source)
        self.assertNotIn("new GetServiceRequest(", self.source)
        self.assertIn("writeServiceRequest(data, mContext.getPackageName(), extras)", self.source)
        self.assertIn("SafeParcelWriter.writeInt(dest, 1, 6)", self.source)
        self.assertIn("SafeParcelWriter.writeInt(dest, 2, FOLSOM_SERVICE_ID)", self.source)
        self.assertIn("SafeParcelWriter.writeString(dest, 4, packageName, false)", self.source)
        self.assertIn("SafeParcelWriter.writeBundle(dest, 7, extras, false)", self.source)
        self.assertIn("SafeParcelWriter.writeBoolean(dest, 12, false)", self.source)
        self.assertIn("SafeParcelWriter.finishObjectHeader(dest, header)", self.source)
        self.assertIn("data.writeInterfaceToken(GMS_SERVICE_BROKER_DESCRIPTOR)", self.source)
        self.assertIn("data.writeStrongBinder(callbacks)", self.source)
        self.assertNotIn("IGmsServiceBroker.Stub", self.source)
        self.assertNotIn("IGmsCallbacks.Stub", self.source)

    def test_callbacks_are_handled_without_unavailable_connection_info_class(self):
        self.assertIn("private final class GmsCallbacksBinder extends Binder", self.source)
        self.assertIn("case IBinder.FIRST_CALL_TRANSACTION + 2", self.source)
        self.assertNotIn("import com.google.android.gms.common.internal.ConnectionInfo;", self.source)


if __name__ == "__main__":
    unittest.main()
