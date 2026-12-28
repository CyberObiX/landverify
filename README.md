# LandVerify

A small tool that checks a land purchase before you pay — document
completeness, survey plan number format, and the red flags that most
often appear in disputed or fraudulent land sales.

## The problem

Buying land is one of the biggest payments most people ever make, and
it is also one of the easiest to get wrong. A seller produces a deed
but no survey plan, or a survey plan but no title document. The price
is far below the area norm, payment must be cash with no receipt, or
two different people claim the same plot. By the time the buyer finds
out, the money is gone and the land is in dispute.

This tool checks what the seller has actually produced against the
minimum documents expected for the title type, and explains every gap
and warning sign it finds — before any money changes hands.

## What it checks

| Check | Why it matters |
| --- | --- |
| Document completeness | Which expected documents are present and which are missing, for the title type claimed |
| Survey plan number format | Shape only: `SS/LLL/NNNN/YYYY` (see below) |
| No survey plan | Without one, the plot's boundaries cannot be checked at all |
| No title document | Seller cannot produce any C of O, R of O, deed or consent |
| Price far below the area norm | A price that looks too good is often the bait |
| Cash only, no receipt | A cash payment with no paper trail is hard to prove later |
| Plot in the DEMO dispute list | Fictional demo data — shows what a dispute match looks like |
| Multiple claims on the same plot | Until the true owner is established, the sale cannot safely go ahead |
| No verifiable surveyor | A genuine plan is drawn by a licensed surveyor whose details can be checked |

### Title types and the documents expected for each

| Title type | Minimum expected documents |
| --- | --- |
| Certificate of Occupancy (C of O) | Survey plan, C of O, Deed of Assignment, Governor's Consent, payment receipt |
| Right of Occupancy (R of O) | Survey plan, R of O, Deed of Assignment, payment receipt |
| Deed of Assignment | Survey plan, Deed of Assignment, Governor's Consent, C of O, payment receipt |
| Governor's Consent | Survey plan, Governor's Consent, Deed of Assignment, C of O, payment receipt |
| Survey plan only (no registered title) | Survey plan, Deed of Assignment, family/community consent letter, payment receipt |

These are the usual documents a careful buyer asks to see; they are
not a legal definition, and the exact set can vary by state.

### Survey plan number format

Survey plan numbers are checked against this documented shape only:

```
SS/LLL/NNNN/YYYY
```

- `SS` — 2-letter state code, e.g. `NS` (Nasarawa), `LA` (Lagos), `FC` (FCT)
- `LLL` — 3–4 letter LGA / district code, e.g. `KEF` (Keffi), `AMAC`
- `NNNN` — 1–6 digit serial number
- `YYYY` — 4-digit year the plan was drawn

Example of a correctly shaped number: `NS/KEF/1234/2024`.

**This is a format-only check.** Real survey plan numbers vary by
state and by surveyor, and a number that matches this shape can still
be fake, copied from another plot, or long superseded. Confirm a
survey plan with a licensed surveyor and at the state
Surveyor-General's office — never from the number alone.

Scores run 0–100: **LOW** (0–19), **MEDIUM** (20–39), **HIGH** (40–59),
**VERY HIGH** (60+). A high score means "do not pay yet — verify at
the land registry and get a lawyer's review", never "this sale is
definitely fraud", and a low score is not proof the land is safe.

## Install

No dependencies — Python 3.10+ standard library only.

```bash
git clone https://github.com/CyberObiX/landverify.git
cd landverify
```

## Run

**Command line — the built-in example:**

```bash
python cli.py --example
```

**Command line — your own case as JSON:**

```bash
python cli.py --file examples/example_case.json
```

**Command line — flags:**

```bash
python cli.py --title-type deed --survey-plan NS/KEF/1234/2024 \
  --state Nasarawa --lga Keffi --plot "Plot 14, Demo Layout" \
  --has-survey-plan --has-deed --cash-only --below-market
```

**Command line — interactive:**

```bash
python cli.py
```

**Web UI:**

```bash
python app.py
# open http://127.0.0.1:8007
```

## Example

```bash
$ python cli.py --example

Risk score: 85/100 — VERY HIGH risk
====================================================
Title type: Deed of Assignment
Survey plan: 'NS/KEF/1234/2024' matches the documented shape
(SS/LLL/NNNN/YYYY). Format-only: this does not confirm the plan
exists or belongs to this plot.

Document completeness:
  [x] Survey plan
  [x] Deed of Assignment
  [ ] Governor's Consent
  [ ] Certificate of Occupancy (C of O)
  [ ] Payment receipt(s) for the land

Findings:
[10 pts] missing_document
         Missing: Governor's Consent. Ask the seller to produce it
         before you pay anything.
[10 pts] missing_document
         Missing: Certificate of Occupancy (C of O). Ask the seller
         to produce it before you pay anything.
[10 pts] missing_document
         Missing: Payment receipt(s) for the land. Ask the seller to
         produce it before you pay anything.
[20 pts] cash_only_no_receipt
         The seller insists on cash with no receipt. A cash payment
         with no paper trail is very hard to prove later. Pay by bank
         transfer and insist on a signed receipt.
[35 pts] demo_dispute_match
         The plot matches a DEMO dispute entry: Plot 14, Demo Layout,
         Keffi — DEMO dispute entry — multiple claimants recorded
         (fictional). This is fictional demo data, not a real registry
         record. Confirm any dispute at the state land registry.

What to do:
  - Do not pay yet. The risks found here must be resolved first.
  - Ask the seller to produce the missing documents and the survey
    plan, and verify them at the land registry.
  - Do a search at the state land registry / Ministry of Lands before
    you pay anything — this tool cannot do that search for you.
  - Have a lawyer review every document the seller produces.
  - Pay by bank transfer, never cash, and keep a signed receipt.
```

The example case is fictional. Every plot, layout and dispute entry
in it is invented; no real land, seller or dispute is described.

## Project structure

```
landverify/
├── checker.py             # scoring engine (all checks live here)
├── cli.py                 # command-line interface
├── app.py                 # web UI (stdlib http.server, port 8007)
├── examples/
│   └── example_case.json
└── tests/
    └── test_checker.py
```

## Tests

```bash
python -m unittest discover -s tests -v
```

## What this cannot do

- **It does NOT access any real land registry.** There is no
  connection to any state land registry, Ministry of Lands, or
  Surveyor-General's office. It cannot look up a plot, a title, or a
  survey plan.
- **It cannot confirm ownership.** No score from this tool proves who
  owns a plot, or that a document is genuine. A complete-looking set
  of papers can still be fake.
- **The dispute list is fictional demo data.** The plots in it do not
  exist. A real dispute check can only be done at the state land
  registry / Ministry of Lands.
- **The survey plan check is format-only.** It checks the shape of the
  number, nothing more.
- **It is not legal advice.** The only real verification is a search
  at the state land registry / Ministry of Lands and a lawyer's review
  of the documents.

## Notes and limits

- The expected-document sets are the usual minimums a careful buyer
  asks for; the exact set can vary by state and by the history of the
  plot.
- Price comparisons rely on the buyer knowing the area norm — the tool
  does not know market prices.
- Everything runs locally. Nothing you enter is sent anywhere.

## License

MIT — see [LICENSE](LICENSE).
