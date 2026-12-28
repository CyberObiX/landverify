"""Command-line interface for LandVerify.

Usage:
    python cli.py --example
    python cli.py --file examples/example_case.json
    python cli.py --title-type deed --survey-plan NS/KEF/1234/2024 \\
        --state Nasarawa --lga Keffi --plot "Plot 14, Demo Layout" \\
        --has-survey-plan --has-deed --cash-only --below-market
    python cli.py --interactive

Run without arguments to be prompted for the details interactively.

Survey plan numbers are checked against the documented shape only:
SS/LLL/NNNN/YYYY (e.g. NS/KEF/1234/2024). A matching shape does not
mean the plan is real. The dispute list is fictional DEMO data.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from checker import TITLE_TYPE_LABELS, analyse

EXAMPLE_FILE = Path(__file__).parent / "examples" / "example_case.json"


def _print_report(report, title_type: str) -> None:
    print(f"\nRisk score: {report.score}/100 — {report.verdict} risk")
    print("=" * 52)
    print(f"Title type: {TITLE_TYPE_LABELS.get(title_type, title_type)}")
    print(f"Survey plan: {report.survey_plan_note}")
    print("\nDocument completeness:")
    for item in report.completeness:
        mark = "[x]" if item.present else "[ ]"
        print(f"  {mark} {item.document}")
    print("\nFindings:")
    if report.findings:
        for finding in report.findings:
            print(f"[{finding.points:>2} pts] {finding.check}")
            print(f"         {finding.detail}")
    else:
        print("  None — no red flags found.")
    print("\nWhat to do:")
    for tip in report.advice:
        print(f"  - {tip}")


def _ask(prompt: str) -> str:
    return input(prompt).strip()


def _ask_yes_no(prompt: str) -> bool:
    return _ask(f"{prompt} (y/n): ").lower().startswith("y")


def _interactive() -> dict:
    print("Enter the details of the land purchase. "
          "Leave a field blank if unknown.\n")
    print("Title types: cofo (Certificate of Occupancy), rofo (Right of")
    print("Occupancy), deed (Deed of Assignment), consent (Governor's")
    print("Consent), survey_only (survey plan only, no registered title).\n")
    case: dict = {
        "title_type": _ask("Title type: ") or "cofo",
        "survey_plan": _ask(
            "Survey plan number (shape SS/LLL/NNNN/YYYY, e.g. NS/KEF/1234/2024): "
        ),
        "state": _ask("State: "),
        "lga": _ask("LGA: "),
        "plot": _ask("Plot / layout (e.g. Plot 14, Demo Layout): "),
    }
    for key, label in (
        ("has_survey_plan", "Seller produced a survey plan?"),
        ("has_cofo", "Seller produced a Certificate of Occupancy?"),
        ("has_rofo", "Seller produced a Right of Occupancy?"),
        ("has_deed", "Seller produced a Deed of Assignment?"),
        ("has_consent", "Seller produced Governor's Consent?"),
        ("has_receipt", "Seller produced payment receipt(s)?"),
        ("has_family_consent", "Seller produced a family/community consent letter?"),
    ):
        case[key] = _ask_yes_no(label)
    for key, label in (
        ("no_title", "Seller cannot produce ANY title document?"),
        ("cash_only", "Seller insists on cash with no receipt?"),
        ("below_market", "Price far below similar plots in the area?"),
        ("multiple_claims", "Other people claim this same plot?"),
        ("no_surveyor", "No licensed surveyor can be verified for this plot?"),
    ):
        case[key] = _ask_yes_no(label)
    return case


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Check a land purchase for document gaps and red flags."
    )
    parser.add_argument("--file", help="JSON file with the case details")
    parser.add_argument("--example", action="store_true",
                        help="Check the built-in example case")
    parser.add_argument("--interactive", action="store_true",
                        help="Enter the case interactively")
    parser.add_argument("--title-type", default="cofo",
                        choices=sorted(TITLE_TYPE_LABELS),
                        help="Title type the seller claims")
    parser.add_argument("--survey-plan", default="",
                        help="Survey plan number (checked for shape only)")
    parser.add_argument("--state", default="")
    parser.add_argument("--lga", default="")
    parser.add_argument("--plot", default="",
                        help="Plot / layout description")
    parser.add_argument("--has-survey-plan", action="store_true")
    parser.add_argument("--has-cofo", action="store_true")
    parser.add_argument("--has-rofo", action="store_true")
    parser.add_argument("--has-deed", action="store_true")
    parser.add_argument("--has-consent", action="store_true")
    parser.add_argument("--has-receipt", action="store_true")
    parser.add_argument("--has-family-consent", action="store_true")
    parser.add_argument("--no-title", action="store_true",
                        help="Seller cannot produce any title document")
    parser.add_argument("--cash-only", action="store_true",
                        help="Seller insists on cash with no receipt")
    parser.add_argument("--below-market", action="store_true",
                        help="Price far below the area norm")
    parser.add_argument("--multiple-claims", action="store_true",
                        help="Other people claim the same plot")
    parser.add_argument("--no-surveyor", action="store_true",
                        help="No verifiable licensed surveyor")
    parser.add_argument("--json", action="store_true",
                        help="Print the report as JSON")
    args = parser.parse_args(argv)

    if args.example:
        case = json.loads(EXAMPLE_FILE.read_text(encoding="utf-8"))
    elif args.file:
        case = json.loads(Path(args.file).read_text(encoding="utf-8"))
    elif args.interactive or len(sys.argv) == 1:
        case = _interactive()
    else:
        case = {
            "title_type": args.title_type,
            "survey_plan": args.survey_plan,
            "state": args.state,
            "lga": args.lga,
            "plot": args.plot,
            "has_survey_plan": args.has_survey_plan,
            "has_cofo": args.has_cofo,
            "has_rofo": args.has_rofo,
            "has_deed": args.has_deed,
            "has_consent": args.has_consent,
            "has_receipt": args.has_receipt,
            "has_family_consent": args.has_family_consent,
            "no_title": args.no_title,
            "cash_only": args.cash_only,
            "below_market": args.below_market,
            "multiple_claims": args.multiple_claims,
            "no_surveyor": args.no_surveyor,
        }

    report = analyse(case)

    if args.json:
        print(json.dumps(
            {
                "score": report.score,
                "verdict": report.verdict,
                "survey_plan_valid": report.survey_plan_valid,
                "survey_plan_note": report.survey_plan_note,
                "completeness": [
                    {"document": item.document, "present": item.present}
                    for item in report.completeness
                ],
                "findings": [
                    {"check": f.check, "points": f.points,
                     "detail": f.detail} for f in report.findings
                ],
                "advice": report.advice,
            },
            indent=2,
        ))
    else:
        _print_report(report, str(case.get("title_type") or "cofo"))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
