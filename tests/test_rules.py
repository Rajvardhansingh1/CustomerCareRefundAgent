import unittest
from datetime import date, datetime, timezone

from wapas.rules import (IST, Category, add_months, ecommerce_timeline,
                         failed_payment_timeline, ombudsman_window)


class RulesTest(unittest.TestCase):
    def test_ecommerce_deadlines(self):
        t = ecommerce_timeline(datetime(2026, 12, 1, 10, 0, tzinfo=IST))
        self.assertEqual(t.deadlines[0].due, datetime(2026, 12, 3, 10, 0, tzinfo=IST))
        self.assertEqual(t.deadlines[1].due, date(2027, 1, 1))

    def test_ecommerce_uses_india_date_not_utc(self):
        # 31 Jan 20:00 UTC is already 1 Feb in India (S-29).
        t = ecommerce_timeline(datetime(2027, 1, 31, 20, 0, tzinfo=timezone.utc))
        self.assertEqual(t.deadlines[1].due, date(2027, 3, 1))

    def test_ecommerce_rejects_naive_datetime(self):
        with self.assertRaises(ValueError):
            ecommerce_timeline(datetime(2026, 12, 1, 10, 0))

    def test_month_end_clamps(self):
        self.assertEqual(add_months(date(2027, 1, 31), 1), date(2027, 2, 28))
        self.assertEqual(add_months(date(2028, 1, 31), 1), date(2028, 2, 29))

    def test_upi_p2p_compensation(self):
        t = failed_payment_timeline(Category.UPI_P2P, date(2026, 12, 1),
                                    today=date(2026, 12, 6))
        self.assertEqual(t.deadlines[0].due, date(2026, 12, 2))
        self.assertIn("Rs 400", t.notes[0])

    def test_merchant_t_plus_5_not_late(self):
        t = failed_payment_timeline(Category.UPI_MERCHANT, date(2026, 12, 1),
                                    today=date(2026, 12, 6))
        self.assertEqual(t.notes, [])

    def test_ombudsman_no_reply(self):
        # RB-IOS 2026: after 30 days, then within 90 days of that.
        earliest, latest = ombudsman_window(date(2026, 12, 1))
        self.assertEqual(earliest, date(2026, 12, 31))
        self.assertEqual(latest, date(2027, 3, 31))

    def test_ombudsman_early_unsatisfactory_reply(self):
        # Reply on day 5: can file at once; 90 days run from day 30.
        earliest, latest = ombudsman_window(date(2026, 12, 1), date(2026, 12, 5))
        self.assertEqual(earliest, date(2026, 12, 5))
        self.assertEqual(latest, date(2027, 3, 31))

    def test_ombudsman_late_reply_extends_limit(self):
        # Last communication after day 30: 90 days run from the reply.
        earliest, latest = ombudsman_window(date(2026, 10, 1), date(2026, 12, 1))
        self.assertEqual(earliest, date(2026, 10, 31))
        self.assertEqual(latest, date(2027, 3, 1))

    def test_card_online_has_no_coded_reversal_rule(self):
        # Unverified from the official source (rules.UNVERIFIED).
        with self.assertRaises(ValueError):
            failed_payment_timeline(Category.CARD_ONLINE, date(2026, 12, 1))

    def test_ombudsman_satisfactory_reply_blocks(self):
        earliest, _ = ombudsman_window(date(2026, 12, 1), date(2026, 12, 5), True)
        self.assertIsNone(earliest)

    def test_rejects_non_payment_category(self):
        with self.assertRaises(ValueError):
            failed_payment_timeline(Category.ECOMMERCE, date(2026, 12, 1))


if __name__ == "__main__":
    unittest.main()
