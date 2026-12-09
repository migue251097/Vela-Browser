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

    def test_uses_stable_gms_service_broker_aidl_transaction(self):
        self.assertIn("GMS_SERVICE_BROKER_DESCRIPTOR", self.source)
        self.assertIn("GMS_CALLBACKS_DESCRIPTOR", self.source)
        self.assertIn("IBinder.FIRST_CALL_TRANSACTION + 45", self.source)
        self.assertIn("new GetServiceRequest(", self.source)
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
