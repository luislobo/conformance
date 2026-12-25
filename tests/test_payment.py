from pathlib import Path
import unittest

from conformance import check


class PaymentTest(unittest.TestCase):
    def test_native_runtimes(self):
        self.assertEqual(check(Path("examples/payment/matrix.json")), (9, 3))
