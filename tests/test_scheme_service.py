import os, pathlib, unittest
from services import scheme_service as ss, ai_service as ai


class SchemeTests(unittest.TestCase):
    def test_retrieval(self):
        self.assertEqual(ss.get_scheme("pmfby")["official_source"], "https://pmfby.gov.in/")
        self.assertIsNone(ss.get_scheme("nope"))
        for s in ss.all_schemes():
            for k in ("id", "name", "purpose", "benefits", "eligibility", "official_source", "last_verified"):
                self.assertTrue(s[k], (s["id"], k))

    def test_scenario_a_crop_damage(self):
        self.assertEqual(ss.match_schemes("मेरी फसल बारिश से खराब हो गई है। मुझे सरकारी मदद चाहिए।")[0]["id"], "pmfby")

    def test_scenario_b_farmer(self):
        self.assertEqual(ss.match_schemes("मैं किसान हूँ। मुझे खेती के लिए सरकारी सहायता चाहिए।")[0]["id"], "pm_kisan")

    def test_scenario_c_unknown(self):
        self.assertEqual(ss.match_schemes("मेरी बेटी की शादी के लिए पैसे चाहिए"), [])

    def test_assess_three_states(self):
        self.assertEqual(ss.assess("pm_kisan", {}), ss.INSUFFICIENT)
        self.assertEqual(ss.assess("pm_kisan", {"is_farmer": True, "owns_land": True}), ss.POTENTIAL)
        self.assertEqual(ss.assess("pm_kisan", {"is_farmer": True, "owns_land": False}), ss.INELIGIBLE)
        self.assertEqual(ss.assess("pmfby", {"is_farmer": True, "insured": False}), ss.INELIGIBLE)

    def test_checklist(self):
        self.assertTrue(any("आधार" in i for i in ss.checklist(ss.get_scheme("pm_kisan"))))


class AITests(unittest.TestCase):
    def setUp(self):
        self._k = os.environ.pop("GEMINI_API_KEY", None)

    def tearDown(self):
        if self._k:
            os.environ["GEMINI_API_KEY"] = self._k

    def test_demo_mode_without_key(self):
        r = ai.respond([{"role": "user", "content": "मेरी फसल बारिश से खराब हो गई है"}])
        self.assertEqual(r.mode, "demo")
        self.assertIn("pmfby", r.scheme_ids)
        self.assertTrue(r.follow_up)
        self.assertIn("डेमो", r.notice)

    def test_demo_unknown_points_to_myscheme(self):
        r = ai.respond([{"role": "user", "content": "मेरी बेटी की शादी के लिए पैसे चाहिए"}])
        self.assertIn("myscheme.gov.in", r.text)
        self.assertEqual(r.scheme_ids, [])

    def test_validate_drops_unknown_and_bad_status(self):
        r = ai.validate({"reply_hindi": "नमस्ते", "scheme_ids": ["pmfby", "fake"], "statuses": {"pmfby": "guaranteed"}})
        self.assertEqual(r.scheme_ids, ["pmfby"])
        self.assertEqual(r.statuses["pmfby"], ss.INSUFFICIENT)
        with self.assertRaises(ValueError):
            ai.validate({"reply_hindi": ""})

    def test_no_hardcoded_keys(self):
        for p in pathlib.Path(__file__).parent.parent.rglob("*.py"):
            self.assertNotIn("AI" + "za" + "Sy", p.read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
