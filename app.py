"""Web UI for LandVerify (standard library only).

Run:
    python app.py            # serves on http://127.0.0.1:8007
    python app.py --port 8080

Everything runs locally; nothing you enter is sent anywhere.
The dispute list is fictional DEMO data — this tool does not access
any real land registry.
"""

from __future__ import annotations

import argparse
import html
import urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from checker import TITLE_TYPE_LABELS, analyse

FORM_HTML = """<!DOCTYPE html>
<html lang="en">
<head><meta charset="utf-8"><title>LandVerify — Land Title Checker</title>
<style>
body {{ font-family: sans-serif; max-width: 720px; margin: 2em auto; padding: 0 1em; }}
label {{ display: block; margin-top: 1em; font-weight: bold; }}
input, select {{ width: 100%; padding: 0.5em; margin-top: 0.25em; }}
button {{ margin-top: 1em; padding: 0.6em 1.2em; font-size: 1em; }}
.score {{ font-size: 1.4em; font-weight: bold; }}
li {{ margin-bottom: 0.5em; }}
table {{ border-collapse: collapse; margin-top: 1em; }}
th, td {{ border: 1px solid #999; padding: 0.4em 0.8em; text-align: left; }}
.demo {{ background: #fff3cd; border: 1px solid #d4a017; padding: 0.8em; }}
</style></head>
<body>
<h1>LandVerify — Land Title Checker</h1>
<p>Enter the details of a land purchase you are considering and get a
risk score, a document completeness table and a plain-language action
list. Nothing leaves this computer.</p>
<p class="demo"><b>Demo data:</b> the dispute list is fictional and labelled
DEMO. This tool does <b>not</b> access any real land registry and cannot
confirm ownership. Only a search at the state land registry / Ministry
of Lands and a lawyer's review can verify a title.</p>
<form method="post" action="/">
  <label>Title type the seller claims
    <select name="title_type">
      <option value="cofo" {cofo_sel}>Certificate of Occupancy</option>
      <option value="rofo" {rofo_sel}>Right of Occupancy</option>
      <option value="deed" {deed_sel}>Deed of Assignment</option>
      <option value="consent" {consent_sel}>Governor's Consent</option>
      <option value="survey_only" {survey_only_sel}>Survey plan only (no registered title)</option>
    </select></label>
  <label>Survey plan number <input name="survey_plan" value="{survey_plan}"></label>
  <p><small>Shape checked only: SS/LLL/NNNN/YYYY, e.g. NS/KEF/1234/2024.
  A matching shape does not mean the plan is real.</small></p>
  <label>State <input name="state" value="{state}"></label>
  <label>LGA <input name="lga" value="{lga}"></label>
  <label>Plot / layout <input name="plot" value="{plot}"></label>
  <label><input type="checkbox" name="has_survey_plan" {survey_plan_checked}> Seller produced a survey plan</label>
  <label><input type="checkbox" name="has_cofo" {cofo_checked}> Seller produced a Certificate of Occupancy</label>
  <label><input type="checkbox" name="has_rofo" {rofo_checked}> Seller produced a Right of Occupancy</label>
  <label><input type="checkbox" name="has_deed" {deed_checked}> Seller produced a Deed of Assignment</label>
  <label><input type="checkbox" name="has_consent" {consent_checked}> Seller produced Governor's Consent</label>
  <label><input type="checkbox" name="has_receipt" {receipt_checked}> Seller produced payment receipt(s)</label>
  <label><input type="checkbox" name="has_family_consent" {family_checked}> Seller produced a family/community consent letter</label>
  <label><input type="checkbox" name="no_title" {no_title_checked}> Seller cannot produce ANY title document</label>
  <label><input type="checkbox" name="cash_only" {cash_checked}> Seller insists on cash with no receipt</label>
  <label><input type="checkbox" name="below_market" {below_checked}> Price far below similar plots in the area</label>
  <label><input type="checkbox" name="multiple_claims" {claims_checked}> Other people claim this same plot</label>
  <label><input type="checkbox" name="no_surveyor" {surveyor_checked}> No licensed surveyor can be verified for this plot</label>
  <button type="submit">Check this land purchase</button>
</form>
{result}
</body></html>
"""

RESULT_HTML = """<hr>
<p class="score">Risk score: {score}/100 — {verdict} risk</p>
<p>{survey_note}</p>
<h2>Document completeness</h2>
<table>
<tr><th>Document</th><th>Produced?</th></tr>
{completeness}
</table>
<h2>Red flags</h2>
<ul>{findings}</ul>
<h2>What to do</h2>
<ul>{advice}</ul>
"""


def _render_result(report) -> str:
    rows = "".join(
        f"<tr><td>{html.escape(item.document)}</td>"
        f"<td>{'Yes' if item.present else 'No — missing'}</td></tr>"
        for item in report.completeness
    )
    if report.findings:
        findings = "".join(
            f"<li><b>[{f.points} pts] {html.escape(f.check)}</b> — "
            f"{html.escape(f.detail)}</li>"
            for f in report.findings
        )
    else:
        findings = "<li>None — no red flags found.</li>"
    advice = "".join(f"<li>{html.escape(a)}</li>" for a in report.advice)
    return RESULT_HTML.format(
        score=report.score,
        verdict=html.escape(report.verdict),
        survey_note=html.escape(report.survey_plan_note),
        completeness=rows,
        findings=findings,
        advice=advice,
    )


def _empty_values() -> dict:
    return {
        "title_type": "cofo",
        "survey_plan": "", "state": "", "lga": "", "plot": "",
        "has_survey_plan": False, "has_cofo": False, "has_rofo": False,
        "has_deed": False, "has_consent": False, "has_receipt": False,
        "has_family_consent": False, "no_title": False,
        "cash_only": False, "below_market": False,
        "multiple_claims": False, "no_surveyor": False,
    }


def _form_values(values: dict, result: str) -> str:
    def sel(key: str) -> str:
        return "selected" if values["title_type"] == key else ""

    def chk(key: str) -> str:
        return "checked" if values[key] else ""

    return FORM_HTML.format(
        cofo_sel=sel("cofo"), rofo_sel=sel("rofo"), deed_sel=sel("deed"),
        consent_sel=sel("consent"), survey_only_sel=sel("survey_only"),
        survey_plan=html.escape(values["survey_plan"]),
        state=html.escape(values["state"]),
        lga=html.escape(values["lga"]),
        plot=html.escape(values["plot"]),
        survey_plan_checked=chk("has_survey_plan"),
        cofo_checked=chk("has_cofo"),
        rofo_checked=chk("has_rofo"),
        deed_checked=chk("has_deed"),
        consent_checked=chk("has_consent"),
        receipt_checked=chk("has_receipt"),
        family_checked=chk("has_family_consent"),
        no_title_checked=chk("no_title"),
        cash_checked=chk("cash_only"),
        below_checked=chk("below_market"),
        claims_checked=chk("multiple_claims"),
        surveyor_checked=chk("no_surveyor"),
        result=result,
    )


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):  # keep the console quiet
        pass

    def _send(self, body: str) -> None:
        data = body.encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self) -> None:  # noqa: N802 - http.server naming
        self._send(_form_values(_empty_values(), ""))

    def do_POST(self) -> None:  # noqa: N802 - http.server naming
        length = int(self.headers.get("Content-Length", 0))
        fields = urllib.parse.parse_qs(
            self.rfile.read(length).decode("utf-8", "replace"))

        def get(name: str) -> str:
            return fields.get(name, [""])[0].strip()

        values = _empty_values()
        values["title_type"] = get("title_type") or "cofo"
        if values["title_type"] not in TITLE_TYPE_LABELS:
            values["title_type"] = "cofo"
        for key in ("survey_plan", "state", "lga", "plot"):
            values[key] = get(key)
        for key in (
            "has_survey_plan", "has_cofo", "has_rofo", "has_deed",
            "has_consent", "has_receipt", "has_family_consent",
            "no_title", "cash_only", "below_market", "multiple_claims",
            "no_surveyor",
        ):
            values[key] = key in fields
        report = analyse(values)
        self._send(_form_values(values, _render_result(report)))


def main() -> None:
    parser = argparse.ArgumentParser(description="LandVerify web UI")
    parser.add_argument("--port", type=int, default=8007)
    parser.add_argument("--host", default="127.0.0.1")
    args = parser.parse_args()
    server = ThreadingHTTPServer((args.host, args.port), Handler)
    print(f"Serving on http://{args.host}:{args.port} — press Ctrl+C to stop")
    server.serve_forever()


if __name__ == "__main__":
    main()
