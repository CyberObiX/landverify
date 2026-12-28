"""Tests for LandVerify."""

import json
import unittest
from pathlib import Path

from checker import (
    TITLE_TYPES,
    analyse,
    check_demo_dispute,
    validate_survey_plan,
)

EXAMPLE = json.loads(
    (Path(__file__).parent.parent / "examples" / "example_case.json")
    .read_text(encoding="utf-8")
)


def clean_case(**overrides):
    """A fully documented, low-risk case to build on."""
    case = {
        "title_type": "cofo",
        "survey_plan": "NS/KEF/1234/2024",
        "state": "Nasarawa",
        "lga": "Keffi",
        "plot": "Plot 99, Sunshine Layout",
        "has_survey_plan": True,
        "has_cofo": True,
        "has_rofo": False,
        "has_deed": True,
        "has_consent": True,
        "has_receipt": True,
        "has_family_consent": False,
        "no_title": False,
        "cash_only": False,
        "below_market": False,
        "multiple_claims": False,
        "no_surveyor": False,
    }
    case.update(overrides)
    return case


class TestSurveyPlanFormat(unittest.TestCase):
    def test_valid_format(self):
        valid, _ = validate_survey_plan("NS/KEF/1234/2024")
        self.assertTrue(valid)

    def test_valid_format_lowercase_is_accepted(self):
        valid, _ = validate_survey_plan("ns/kef/1234/2024")
        self.assertTrue(valid)

    def test_valid_format_four_letter_lga_code(self):
        valid, _ = validate_survey_plan("LA/AMAC/42/2023")
        self.assertTrue(valid)

    def test_invalid_format_missing_year(self):
        valid, note = validate_survey_plan("NS/KEF/1234")
        self.assertFalse(valid)
        self.assertIn("SS/LLL/NNNN/YYYY", note)

    def test_invalid_format_wrong_separators(self):
        valid, _ = validate_survey_plan("NS-KEF-1234-2024")
        self.assertFalse(valid)

    def test_blank_number_is_invalid(self):
        valid, note = validate_survey_plan("")
        self.assertFalse(valid)
        self.assertIn("No survey plan number", note)

    def test_invalid_format_flagged_in_report(self):
        report = analyse(clean_case(survey_plan="1234"))
        checks = {f.check for f in report.findings}
        self.assertIn("invalid_survey_plan_format", checks)
        self.assertFalse(report.survey_plan_valid)


class TestCompleteness(unittest.TestCase):
    def test_completeness_cofo_all_present(self):
        report = analyse(clean_case())
        self.assertEqual(len(report.completeness), len(TITLE_TYPES["cofo"]))
        self.assertTrue(all(item.present for item in report.completeness))

    def test_completeness_rofo(self):
        case = clean_case(title_type="rofo", has_rofo=True)
        report = analyse(case)
        docs = {item.document for item in report.completeness}
        self.assertIn("Right of Occupancy (R of O)", docs)
        self.assertNotIn("Certificate of Occupancy (C of O)", docs)
        self.assertTrue(all(item.present for item in report.completeness))

    def test_completeness_deed(self):
        case = clean_case(title_type="deed")
        report = analyse(case)
        docs = {item.document for item in report.completeness}
        self.assertIn("Governor's Consent", docs)
        self.assertTrue(all(item.present for item in report.completeness))

    def test_completeness_consent(self):
        case = clean_case(title_type="consent")
        report = analyse(case)
        docs = {item.document for item in report.completeness}
        self.assertIn("Governor's Consent", docs)
        self.assertTrue(all(item.present for item in report.completeness))

    def test_completeness_survey_only(self):
        case = clean_case(
            title_type="survey_only",
            has_family_consent=True,
        )
        report = analyse(case)
        docs = {item.document for item in report.completeness}
        self.assertIn("Family / community consent letter", docs)
        self.assertNotIn("Certificate of Occupancy (C of O)", docs)
        self.assertTrue(all(item.present for item in report.completeness))

    def test_missing_documents_are_flagged_and_scored(self):
        report = analyse(clean_case(has_consent=False, has_receipt=False))
        missing = [i for i in report.completeness if not i.present]
        self.assertEqual(len(missing), 2)
        missing_findings = [
            f for f in report.findings if f.check == "missing_document"
        ]
        self.assertEqual(len(missing_findings), 2)
        self.assertEqual(report.score, 20)


class TestRedFlags(unittest.TestCase):
    def test_no_survey_plan(self):
        report = analyse(clean_case(has_survey_plan=False))
        self.assertIn("no_survey_plan", {f.check for f in report.findings})
        self.assertGreaterEqual(report.score, 25)

    def test_no_title_document(self):
        report = analyse(clean_case(no_title=True))
        self.assertIn("no_title_document", {f.check for f in report.findings})
        self.assertGreaterEqual(report.score, 30)

    def test_below_market_price(self):
        report = analyse(clean_case(below_market=True))
        self.assertIn("below_market_price", {f.check for f in report.findings})
        self.assertGreaterEqual(report.score, 15)

    def test_cash_only_no_receipt(self):
        report = analyse(clean_case(cash_only=True))
        self.assertIn("cash_only_no_receipt", {f.check for f in report.findings})
        self.assertGreaterEqual(report.score, 20)

    def test_demo_dispute_match(self):
        report = analyse(clean_case(plot="Plot 14, Demo Layout"))
        self.assertIn("demo_dispute_match", {f.check for f in report.findings})
        self.assertGreaterEqual(report.score, 35)

    def test_demo_dispute_lookup_is_fictional(self):
        entry = check_demo_dispute("Plot 14, Demo Layout", "Nasarawa", "Keffi")
        self.assertIsNotNone(entry)
        self.assertIn("DEMO", entry["note"])

    def test_no_demo_dispute_for_other_plots(self):
        self.assertIsNone(
            check_demo_dispute("Plot 99, Sunshine Layout", "Nasarawa", "Keffi")
        )

    def test_multiple_claims(self):
        report = analyse(clean_case(multiple_claims=True))
        self.assertIn("multiple_claims", {f.check for f in report.findings})
        self.assertGreaterEqual(report.score, 25)

    def test_no_verifiable_surveyor(self):
        report = analyse(clean_case(no_surveyor=True))
        self.assertIn("no_verifiable_surveyor", {f.check for f in report.findings})
        self.assertGreaterEqual(report.score, 15)


class TestOverallCases(unittest.TestCase):
    def test_clean_documents_low_risk(self):
        report = analyse(clean_case())
        self.assertEqual(report.score, 0)
        self.assertEqual(report.verdict, "LOW")
        self.assertFalse(report.findings)
        self.assertIn("land registry", " ".join(report.advice))

    def test_example_case_scores_very_high(self):
        report = analyse(EXAMPLE)
        self.assertEqual(report.verdict, "VERY HIGH")
        self.assertGreaterEqual(report.score, 60)
        checks = {f.check for f in report.findings}
        self.assertIn("demo_dispute_match", checks)
        self.assertIn("cash_only_no_receipt", checks)
        self.assertIn("missing_document", checks)
        self.assertTrue(report.survey_plan_valid)
        self.assertIn("Do not pay yet", report.advice[0])

    def test_combined_high_risk_case(self):
        report = analyse(clean_case(
            has_survey_plan=False,
            survey_plan="",
            no_title=True,
            cash_only=True,
            below_market=True,
            multiple_claims=True,
            no_surveyor=True,
        ))
        self.assertEqual(report.score, 100)  # capped at 100
        self.assertEqual(report.verdict, "VERY HIGH")

    def test_verdict_bands(self):
        self.assertEqual(analyse(clean_case()).verdict, "LOW")
        self.assertEqual(
            analyse(clean_case(below_market=True, no_surveyor=True)).verdict,
            "MEDIUM")
        self.assertEqual(
            analyse(clean_case(below_market=True, cash_only=True,
                               no_surveyor=True)).verdict, "HIGH")
        self.assertEqual(
            analyse(clean_case(no_title=True, cash_only=True,
                               below_market=True)).verdict,
            "VERY HIGH",
        )


if __name__ == "__main__":
    unittest.main()
