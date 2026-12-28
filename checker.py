"""LandVerify — core checks for a land purchase in Nigeria.

Given the details of a land purchase a buyer is considering, this
module checks:

1.  Document completeness — which documents are present versus the
    minimum expected set for the title type, and which are missing.
2.  Survey plan number format — the number is checked against a
    documented shape only. It does NOT confirm that the survey plan
    exists, is genuine, or belongs to the plot.
3.  A red-flag checklist — the warning signs that most often appear in
    disputed or fraudulent land sales.

The result is a risk score (0-100) with a verdict band and a plain
action list. A low score is not proof the land is safe, and a high
score is not proof of fraud. Nothing here accesses any real land
registry and nothing here can confirm ownership. The only real
verification is a search at the state land registry / Ministry of
Lands and a lawyer's review.

All demo data in this module is fictional and labelled DEMO.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

# ---------------------------------------------------------------------------
# Survey plan number format
# ---------------------------------------------------------------------------
# Documented pattern (FORMAT-ONLY check):
#
#     SS/LLL/NNNN/YYYY
#
#   SS    - 2-letter state code, e.g. NS (Nasarawa), LA (Lagos), FC (FCT)
#   LLL   - 3-4 letter LGA / district code, e.g. KEF (Keffi), AMAC, IKO
#   NNNN  - 1-6 digit serial number
#   YYYY  - 4-digit year the plan was drawn
#
# Example of a correctly shaped number: "NS/KEF/1234/2024".
#
# Real survey plan numbers vary by state and by surveyor, and this
# pattern only checks the SHAPE of the string. A number that matches
# can still be fake, copied from another plot, or long superseded.
# Confirm a survey plan with a licensed surveyor and at the state
# Surveyor-General's office — never from the number alone.
SURVEY_PLAN_PATTERN = re.compile(r"^[A-Z]{2}/[A-Z]{3,4}/\d{1,6}/\d{4}$")

SURVEY_PLAN_FORMAT_HELP = (
    "Expected shape: SS/LLL/NNNN/YYYY — 2-letter state code, 3-4 letter "
    "LGA/district code, serial number, 4-digit year "
    "(e.g. NS/KEF/1234/2024). This is a format-only check; it does not "
    "confirm the plan exists or is genuine."
)


def validate_survey_plan(number: str | None) -> tuple[bool, str]:
    """Check a survey plan number against the documented format.

    Returns (is_valid, note). A blank number is invalid with a note
    saying none was supplied. This is format-only: a match says
    nothing about whether the plan is real.
    """
    if not number or not str(number).strip():
        return False, "No survey plan number was supplied."
    cleaned = str(number).strip().upper()
    if SURVEY_PLAN_PATTERN.match(cleaned):
        return True, (
            f"'{cleaned}' matches the documented shape "
            "(SS/LLL/NNNN/YYYY). Format-only: this does not confirm the "
            "plan exists or belongs to this plot."
        )
    return False, (
        f"'{cleaned}' does not match the documented shape. "
        + SURVEY_PLAN_FORMAT_HELP
    )


# ---------------------------------------------------------------------------
# Data model
# ---------------------------------------------------------------------------


@dataclass
class Finding:
    """One red flag (or informational note) found in the case."""

    check: str
    points: int
    detail: str


@dataclass
class DocumentStatus:
    """One expected document and whether the seller produced it."""

    document: str
    present: bool


@dataclass
class Report:
    """The full result of checking one land purchase."""

    score: int  # 0-100, higher = riskier
    verdict: str  # LOW / MEDIUM / HIGH / VERY HIGH
    findings: list[Finding] = field(default_factory=list)
    completeness: list[DocumentStatus] = field(default_factory=list)
    survey_plan_valid: bool = False
    survey_plan_note: str = ""
    advice: list[str] = field(default_factory=list)


# ---------------------------------------------------------------------------
# Title types and their minimum expected documents
# ---------------------------------------------------------------------------

# Document keys and their plain-language labels.
DOCUMENT_LABELS = {
    "survey_plan": "Survey plan",
    "cofo": "Certificate of Occupancy (C of O)",
    "rofo": "Right of Occupancy (R of O)",
    "deed": "Deed of Assignment",
    "consent": "Governor's Consent",
    "receipt": "Payment receipt(s) for the land",
    "family_consent": "Family / community consent letter",
}

# Minimum documents expected for each title type. These are the usual
# documents a careful buyer asks to see; they are not a legal
# definition, and the exact set can vary by state.
TITLE_TYPES = {
    "cofo": ["survey_plan", "cofo", "deed", "consent", "receipt"],
    "rofo": ["survey_plan", "rofo", "deed", "receipt"],
    "deed": ["survey_plan", "deed", "consent", "cofo", "receipt"],
    "consent": ["survey_plan", "consent", "deed", "cofo", "receipt"],
    "survey_only": ["survey_plan", "deed", "family_consent", "receipt"],
}

TITLE_TYPE_LABELS = {
    "cofo": "Certificate of Occupancy",
    "rofo": "Right of Occupancy",
    "deed": "Deed of Assignment",
    "consent": "Governor's Consent",
    "survey_only": "Survey plan only (no registered title)",
}

# Points added for each expected document the seller cannot produce.
MISSING_DOCUMENT_POINTS = 10


# ---------------------------------------------------------------------------
# DEMO dispute list (fictional — for demonstration only)
# ---------------------------------------------------------------------------
# These plots do not exist. They are invented so the demo can show what
# happens when a plot matches a known dispute. A real dispute check can
# only be done at the state land registry / Ministry of Lands.
DEMO_DISPUTES = [
    {
        "plot": "Plot 14",
        "layout": "Demo Layout",
        "lga": "Keffi",
        "state": "Nasarawa",
        "note": "DEMO dispute entry — multiple claimants recorded (fictional).",
    },
    {
        "plot": "Plot 7",
        "layout": "Demo Layout",
        "lga": "Keffi",
        "state": "Nasarawa",
        "note": "DEMO dispute entry — boundary dispute recorded (fictional).",
    },
    {
        "plot": "Plot 22",
        "layout": "Demo Estate",
        "lga": "Karu",
        "state": "Nasarawa",
        "note": "DEMO dispute entry — ownership contested (fictional).",
    },
]


def check_demo_dispute(plot: str, state: str, lga: str) -> dict | None:
    """Match the plot against the fictional DEMO dispute list.

    Returns the matching DEMO entry, or None. Matching is by the plot
    number and layout name appearing in the supplied description.
    """
    text = f"{plot or ''} {state or ''} {lga or ''}".lower()
    for entry in DEMO_DISPUTES:
        if entry["plot"].lower() in text and entry["layout"].lower() in text:
            return entry
    return None


# ---------------------------------------------------------------------------
# Red-flag weights
# ---------------------------------------------------------------------------

NO_SURVEY_PLAN_POINTS = 25
NO_TITLE_DOCUMENT_POINTS = 30
BELOW_MARKET_POINTS = 15
CASH_ONLY_POINTS = 20
DEMO_DISPUTE_POINTS = 35
MULTIPLE_CLAIMS_POINTS = 25
NO_VERIFIABLE_SURVEYOR_POINTS = 15
INVALID_SURVEY_PLAN_FORMAT_POINTS = 10


# ---------------------------------------------------------------------------
# Analysis
# ---------------------------------------------------------------------------


def analyse(case: dict) -> Report:
    """Check one land purchase and return a scored Report.

    Expected keys (all optional except ``title_type``):
        title_type ("cofo", "rofo", "deed", "consent", "survey_only"),
        survey_plan (the survey plan number string),
        state, lga, plot (location details),
        has_survey_plan, has_cofo, has_rofo, has_deed, has_consent,
        has_receipt, has_family_consent (bools),
        no_title (seller cannot produce any title document),
        cash_only (seller insists on cash with no receipt),
        below_market (price far below the area norm),
        multiple_claims (other people claim the same plot),
        no_surveyor (no verifiable licensed surveyor for the plan).
    """
    title_type = str(case.get("title_type") or "cofo").lower()
    if title_type not in TITLE_TYPES:
        title_type = "cofo"
    expected = TITLE_TYPES[title_type]

    has = {
        key: bool(case.get(f"has_{key}"))
        for key in DOCUMENT_LABELS
    }

    findings: list[Finding] = []

    # 1. Document completeness: every missing expected document adds
    #    points and is listed in the completeness table.
    completeness = [
        DocumentStatus(
            document=DOCUMENT_LABELS[key],
            present=has[key],
        )
        for key in expected
    ]
    for item in completeness:
        if not item.present:
            findings.append(
                Finding(
                    "missing_document",
                    MISSING_DOCUMENT_POINTS,
                    f"Missing: {item.document}. Ask the seller to produce "
                    "it before you pay anything.",
                )
            )

    # 2. Survey plan number format (format-only).
    survey_plan = str(case.get("survey_plan") or "")
    survey_valid, survey_note = validate_survey_plan(survey_plan)
    if has["survey_plan"] and not survey_valid:
        findings.append(
            Finding(
                "invalid_survey_plan_format",
                INVALID_SURVEY_PLAN_FORMAT_POINTS,
                survey_note,
            )
        )
    elif not has["survey_plan"]:
        findings.append(
            Finding(
                "no_survey_plan",
                NO_SURVEY_PLAN_POINTS,
                "No survey plan was produced. Without one, the plot's "
                "boundaries and identity cannot be checked at all.",
            )
        )

    # 3. Seller cannot produce any title document.
    if case.get("no_title"):
        findings.append(
            Finding(
                "no_title_document",
                NO_TITLE_DOCUMENT_POINTS,
                "The seller cannot produce any title document at all — no "
                "C of O, R of O, deed or consent. Do not pay.",
            )
        )

    # 4. Price far below the area norm.
    if case.get("below_market"):
        findings.append(
            Finding(
                "below_market_price",
                BELOW_MARKET_POINTS,
                "The price is far below what similar plots in this area "
                "sell for. A price that looks too good is often the bait "
                "in a land sale that is not what it seems.",
            )
        )

    # 5. Cash only, no receipt.
    if case.get("cash_only"):
        findings.append(
            Finding(
                "cash_only_no_receipt",
                CASH_ONLY_POINTS,
                "The seller insists on cash with no receipt. A cash "
                "payment with no paper trail is very hard to prove later. "
                "Pay by bank transfer and insist on a signed receipt.",
            )
        )

    # 6. Plot appears in the DEMO dispute list (fictional data).
    dispute = check_demo_dispute(
        str(case.get("plot") or ""),
        str(case.get("state") or ""),
        str(case.get("lga") or ""),
    )
    if dispute is not None:
        findings.append(
            Finding(
                "demo_dispute_match",
                DEMO_DISPUTE_POINTS,
                f"The plot matches a DEMO dispute entry: {dispute['plot']}, "
                f"{dispute['layout']}, {dispute['lga']} — {dispute['note']} "
                "This is fictional demo data, not a real registry record. "
                "Confirm any dispute at the state land registry.",
            )
        )

    # 7. Multiple claims on the same plot.
    if case.get("multiple_claims"):
        findings.append(
            Finding(
                "multiple_claims",
                MULTIPLE_CLAIMS_POINTS,
                "More than one person claims this same plot. Until the "
                "true owner is established at the land registry, the sale "
                "cannot safely go ahead.",
            )
        )

    # 8. No verifiable licensed surveyor.
    if case.get("no_surveyor"):
        findings.append(
            Finding(
                "no_verifiable_surveyor",
                NO_VERIFIABLE_SURVEYOR_POINTS,
                "No licensed surveyor can be named or verified for this "
                "plot. A genuine survey plan is drawn and signed by a "
                "licensed surveyor whose details can be checked.",
            )
        )

    score = min(100, sum(f.points for f in findings))
    verdict = _verdict(score)
    return Report(
        score=score,
        verdict=verdict,
        findings=findings,
        completeness=completeness,
        survey_plan_valid=survey_valid,
        survey_plan_note=survey_note,
        advice=_advice(verdict),
    )


def _verdict(score: int) -> str:
    if score >= 60:
        return "VERY HIGH"
    if score >= 40:
        return "HIGH"
    if score >= 20:
        return "MEDIUM"
    return "LOW"


def _advice(verdict: str) -> list[str]:
    base = [
        "Do a search at the state land registry / Ministry of Lands "
        "before you pay anything — this tool cannot do that search for you.",
        "Have a lawyer review every document the seller produces.",
        "Pay by bank transfer, never cash, and keep a signed receipt.",
    ]
    if verdict in ("HIGH", "VERY HIGH"):
        return [
            "Do not pay yet. The risks found here must be resolved first.",
            "Ask the seller to produce the missing documents and the "
            "survey plan, and verify them at the land registry.",
        ] + base
    if verdict == "MEDIUM":
        return [
            "Do not pay yet. Get the missing documents and confirm the "
            "survey plan with a licensed surveyor first.",
        ] + base
    return [
        "The documents look complete, but still verify them at the land "
        "registry — a complete-looking set of papers can still be fake.",
    ] + base
