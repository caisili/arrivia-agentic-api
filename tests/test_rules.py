import unittest

from app.recommendation_engine import build_recommendations


class PartnerRuleTests(unittest.TestCase):
    def test_bank_alpha_excludes_cruise_and_caps_at_three(self):
        payload = build_recommendations("m-1001")
        self.assertLessEqual(len(payload["recommendations"]), 3)
        self.assertTrue(all(r["category"] != "cruise" for r in payload["recommendations"]))

    def test_club_beta_has_no_cap(self):
        payload = build_recommendations("m-2002")
        self.assertEqual(len(payload["recommendations"]), 5)

    def test_retail_gamma_excludes_cruise_and_luxury_caps_two(self):
        payload = build_recommendations("m-3003")
        self.assertLessEqual(len(payload["recommendations"]), 2)
        categories = {r["category"] for r in payload["recommendations"]}
        self.assertTrue(categories.isdisjoint({"cruise", "luxury"}))


if __name__ == "__main__":
    unittest.main()
