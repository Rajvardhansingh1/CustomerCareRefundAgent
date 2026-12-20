import unittest
from datetime import date
from unittest.mock import patch

from fastapi.testclient import TestClient

from wapas.api import app

TODAY = date(2026, 12, 20)


class ApiTest(unittest.TestCase):
    def setUp(self):
        self.client = TestClient(app)
        p = patch("wapas.rules.today_ist", return_value=TODAY)
        p.start()
        self.addCleanup(p.stop)

    def post(self, **body):
        return self.client.post("/api/check", json=body)

    def test_health(self):
        self.assertEqual(self.client.get("/health").json(), {"status": "ok"})

    def test_ecommerce_without_complaint_gives_first_step(self):
        r = self.post(category="ecommerce").json()
        self.assertEqual(r["deadlines"], [])
        self.assertIn("grievance officer", r["next_steps"][0])

    def test_ecommerce_resolution_passed_points_to_helpline(self):
        r = self.post(category="ecommerce", complained_on="2026-11-01").json()
        self.assertEqual([d["due"] for d in r["deadlines"]], ["2026-11-03", "2026-12-01"])
        self.assertTrue(all(d["passed"] for d in r["deadlines"]))
        self.assertIn("1915", r["next_steps"][0])
        self.assertTrue(r["deadlines"][0]["source"]["citation"])

    def test_ecommerce_ack_not_reported_passed_early(self):
        # Sent on 18 Dec: 48 hours from end of day is 20 Dec, not yet passed.
        r = self.post(category="ecommerce", complained_on="2026-12-18").json()
        self.assertFalse(r["deadlines"][0]["passed"])

    def test_upi_compensation_from_rules_engine(self):
        r = self.post(category="upi_p2p", transaction_date="2026-12-10").json()
        self.assertEqual(r["deadlines"][0]["due"], "2026-12-11")
        self.assertEqual(r["days_late"], 9)
        self.assertEqual(r["compensation_owed"], 900)

    def test_upi_reversed_late_counts_until_reversal(self):
        r = self.post(category="upi_p2p", transaction_date="2026-12-10",
                      reversed_on="2026-12-14").json()
        self.assertEqual(r["compensation_owed"], 300)

    def test_ombudsman_window_after_bank_complaint(self):
        r = self.post(category="card_online", transaction_date="2026-10-01",
                      complained_on="2026-10-20").json()
        names = [d["name"] for d in r["deadlines"]]
        self.assertIn("Earliest date to approach the RBI ombudsman", names)
        self.assertIn("cms.rbi.org.in", r["next_steps"][-1])
        last = [d for d in r["deadlines"] if d["name"].startswith("Last date")][0]
        self.assertEqual(last["due"], "2027-02-17")  # 20 Oct + 30 + 90 days
        self.assertIn("2026", last["source"]["citation"])

    def test_card_online_gives_no_unverified_numbers(self):
        r = self.post(category="card_online", transaction_date="2026-12-10").json()
        self.assertEqual(r["deadlines"], [])
        self.assertIsNone(r["compensation_owed"])
        self.assertIn("couldn't confirm", r["next_steps"][0])

    def test_payment_needs_transaction_date(self):
        self.assertEqual(self.post(category="upi_p2p").status_code, 422)

    def test_future_date_rejected(self):
        self.assertEqual(self.post(category="ecommerce", complained_on="2027-01-05").status_code, 422)

    def test_unknown_fields_rejected(self):
        # No personal data accepted: extra fields like a phone number are refused.
        r = self.post(category="ecommerce", phone="9999999999")
        self.assertEqual(r.status_code, 422)

    def test_reversal_before_transaction_rejected(self):
        r = self.post(category="upi_p2p", transaction_date="2026-12-10",
                      reversed_on="2026-12-01")
        self.assertEqual(r.status_code, 422)


if __name__ == "__main__":
    unittest.main()
