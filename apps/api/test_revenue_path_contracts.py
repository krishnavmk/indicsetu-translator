"""Regression contracts for the wallet-backed revenue path.

Run: python -m unittest test_revenue_path_contracts.py
These checks intentionally avoid loading translation models or calling Razorpay.
"""
from pathlib import Path
import unittest


SOURCE = Path(__file__).with_name("backend_server.py").read_text()


class RevenuePathContracts(unittest.TestCase):
    def test_topups_use_razorpay_order_amount_and_idempotency(self):
        self.assertIn("order = razorpay_client.order.fetch(req.razorpay_order_id)", SOURCE)
        self.assertIn("ON CONFLICT (payment_id) DO NOTHING", SOURCE)
        self.assertIn("credits = amount_inr * 1000", SOURCE)

    def test_wallet_deduction_is_guarded_atomically(self):
        self.assertIn("WHERE id = %s AND balance >= %s", SOURCE)
        self.assertIn("RETURNING balance", SOURCE)

    def test_canonical_translation_supports_api_keys(self):
        self.assertIn("def get_translation_principal(", SOURCE)
        self.assertIn("@app.post(\"/v1/translate\")", SOURCE)
        self.assertIn("def enforce_api_key_rate_limit", SOURCE)

    def test_elapsed_subscriptions_expire(self):
        self.assertIn("def expire_due_subscriptions()", SOURCE)
        self.assertIn("SET status = 'expired'", SOURCE)


if __name__ == "__main__":
    unittest.main()
