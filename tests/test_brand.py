import unittest
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from brand import brand

class TestBrand(unittest.TestCase):
    def test_only_targeted_strings(self):
        src='<message name="IDS_PRODUCT_NAME">\n  Bare Browser\n</message>\n<message name="IDS_SHORT_PRODUCT_NAME">Bare</message>\n<message name="OTHER">Bare</message>'
        self.assertEqual(brand(src),'<message name="IDS_PRODUCT_NAME">\n  Vela\n</message>\n<message name="IDS_SHORT_PRODUCT_NAME">Vela</message>\n<message name="OTHER">Bare</message>')
    def test_missing_fails(self):
        with self.assertRaises(ValueError): brand('')
    def test_unknown_fails(self):
        with self.assertRaises(ValueError): brand('<message name="IDS_PRODUCT_NAME">Unexpected</message>')
    def test_idempotent(self):
        src='<message name="IDS_PRODUCT_NAME">Vela</message><message name="IDS_SHORT_PRODUCT_NAME">Vela</message>'
        self.assertEqual(brand(src),src)

    def test_conditional_product_variants(self):
        src='<if expr="testing"><message name="IDS_PRODUCT_NAME">\n            Google Chrome for Testing\n          </message></if><if expr="normal"><message name="IDS_PRODUCT_NAME">Bare Browser</message></if><message name="IDS_SHORT_PRODUCT_NAME">Chrome</message><message name="IDS_SHORT_PRODUCT_NAME">Chromium</message>'
        result=brand(src)
        self.assertEqual(result.count('>Vela</message>'),3)
        self.assertIn('\n            Vela\n          </message>',result)
        self.assertEqual(brand(result),result)
