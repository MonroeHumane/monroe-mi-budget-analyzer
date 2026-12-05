# City Budget Analyzer — Gap Engine Spec v1

Date: December 5, 2026
Companion to: Monroe-MI-Public-Financial-Data-Index.md (the source index)
Purpose: From public data alone, automatically determine which **public-but-not-published**
records would complete the picture of a city's income and spending, and produce a
ranked, FOIA-ready gap register. No game layer. Deterministic rules first;
language models only for extraction and classification, never for inventing figures.

---

## 1. Principle

A published total is a claim. A picture is complete only when every total
decomposes into named components that sum exactly to it, across five questions
for every fund-year:

1. **Source** — where did the money come from, in named pieces?
2. **Destination** — where did it go, to named payees/purposes?
3. **Authority** — what adopted budget, resolution, contract, or grant authorized it?
4. **Payment** — how was it actually paid (check, wire, payroll run)?
5. **Result** — what asset, service, or obligation did it produce or settle?

Any question that cannot be answered from published data is a **gap**, and each
gap must name the single record (or record set) that would resolve it.
A gap is never labelled "expected" or "not an issue." It is OPEN until its
components sum exactly, or its resolving record is obtained or formally refused.

## 2. Inputs (all public; see source index for links)

| Input | What it supplies | Format in |
|---|---|---|
| Adopted budgets (all years posted) | Planned revenue/expenditure by fund & department; positions (FTE); fee schedule; CIP | PDF → tables |
| ACFR / audit (all years posted) | Audited actuals by fund & function; notes (debt, capital assets, interfund, deposits, pension/OPEB); component units; statistical section | PDF → tables + text |
| F-65 filings (data.michigan.gov, Socrata) | Machine-readable revenue/expenditure by fund & account | CSV/API |
| Council agendas, packets, minutes, videos | Authorizations: contracts, awards, amendments, change orders, with amounts | PDF/HTML |
| Purchasing / MITN-BidNet | Bids, addendums, awards >$15,000 | Portal |
| USAspending + Federal Audit Clearinghouse | Federal awards, obligations, outlays; Single Audit / SEFA, findings | Portal/API |
| HUD CPD (ConPlan / AAP / CAPER) | CDBG planned vs. actual by activity | Portal/PDF |
| State payment files (Revenue Sharing, Act 51, state checkbook) | Payer-side amounts to the city | Excel/web |
| Pension/OPEB filings (Form 5572, actuarial valuations) | Funded status, ADC, assumptions, membership | PDF/XLSX |
| Michigan Uniform Chart of Accounts | The *expected* account structure (funds, functions, objects) | Reference |
| Michigan local-government retention schedules | The *expected* record types a city must create and keep | Reference |
| City job descriptions / org chart (document portal) | Internal reports staff are charged with producing (bank recs, quarterly investment reports, p-card audits, Act 51 reports…) | PDF |

Identifiers for entity resolution: city EIN 38-6004638, UEI EL5NR7P8CZ33,
fiscal year July 1–June 30.

## 3. Data model (relational core — the DataHub pattern)

One canonical row per entity, typed links between them, every view a query
over the core. Nothing hardwired per page.

- `funds` (fund_id, name, type: governmental/proprietary/internal/fiduciary/component, major?)
- `fiscal_years` (fy, start, end)
- `accounts` (account_id, fund_id, chart_code, function, object, name) — object may be NULL when the source stops at function level; that NULL is itself data (see Rule G3)
- `amounts` (amount_id, fy, fund_id, account_id, kind: adopted_budget / amended_budget / audited_actual / f65_filing / payer_record, value, source_doc_id, source_page, confidence: PROVEN / STRONGLY INFERRED / WEAKLY INFERRED)
- `documents` (doc_id, title, publisher, date, url, type, hash)
- `mentions` (mention_id, doc_id, page, text_span, points_to_type, points_to_id NULL) — a dangling mention is a reference whose target record is not in the graph
- `vendors`, `grants`, `bonds`, `assets`, `positions`, `component_units`
- `authorizations` (council date, item, amount, vendor_id, contract_id NULL)
- `gaps` (gap_id, fy, fund_id, question: source/destination/authority/payment/result, published_total, decomposed_sum, unexplained_remainder, resolving_record, custodian, foia_text, status: OPEN / REQUESTED / RECEIVED / REFUSED, priority_score)

## 4. Rules — how gaps are detected (deterministic)

- **G1 Expected-inventory rule.** For each fund-year, generate the record set
  that must exist under the Chart of Accounts + retention schedules + the
  city's own job descriptions. Any expected record not found in the published
  corpus (negative-checked per §6) is a gap of question type matching what it
  would prove.
- **G2 Exact-decomposition rule.** For every published total, sum its published
  named components. `unexplained = total − sum(components)`. If unexplained ≠ 0
  (beyond a $1 rounding tolerance), emit a gap for the remainder naming the
  resolving record. Never net unrelated remainders against each other.
- **G3 Granularity-stop rule.** Where a source reports by function but the
  Chart of Accounts requires object-level accounts (personal services,
  supplies, other charges, capital outlay), the distance between the published
  level and the chart level is a gap. Resolving record: the general-ledger /
  expenditure detail by account code for that fund-year.
- **G4 Dangling-reference rule.** Every mention of a contract, grant, bond,
  project, advance, or commitment in a published document creates an expected
  target node. If the target document/amounts are not in the graph, emit a gap
  pre-filled with the mention's vendor, amount, and date.
- **G5 Cross-source rule.** The same quantity reported in two sources
  (budget vs. ACFR, ACFR vs. F-65, city vs. state payer file, city vs.
  USAspending) must agree in value *and scope* (period, population, basis).
  A disagreement is first classified as a scope mismatch (label both scopes);
  only an unexplained same-scope difference becomes a gap, naming the
  record that decides it (usually the underlying filing or ledger).
- **G6 Variance rule.** Amended-budget vs. original-budget and actual vs.
  amended-budget variances above the materiality threshold (§5) with no
  published amendment narrative that decomposes them emit an Authority gap
  (amendment resolutions + the periodic report that first showed the variance).
- **G7 Temporal rule.** Annual-only publication over a 12-month year implies
  periodic internal reporting. Missing months/quarters are a gap class
  (monthly/quarterly financial reports to council), sized by the annual total
  they would distribute.
- **G8 Counterparty rule.** A published aggregate with a known counterparty
  class (suppliers, employees, bondholders, other governments) but no named
  counterparties emits a Destination/Payment gap (AP register, payroll
  register, debt register, custodial distribution detail).

## 5. Scoring & ranking

Materiality base = the dollars the gap would explain (published total or
unexplained remainder, whichever the rule produced).

`priority = log10(dollars) × opacity × risk`

- **opacity**: 1.0 function-level only · 1.25 object-level missing ·
  1.5 counterparty-level missing · 2.0 no published components at all
- **risk**: 1.0 routine · 1.25 audit finding, restatement, or new accounting
  standard touches it · 1.5 uninsured/uncollateralized, related-party /
  component-unit, or subrecipient element

Register is sorted by priority, but every row also shows raw dollars —
the ranking never hides a large simple gap behind a small exotic one.
Thresholds: variances flagged at ≥ $50,000 **or** ≥ 5% of the line,
whichever is smaller; decomposition remainders flagged at any amount
(they are exactness failures, not estimates).

## 6. Negative check (before any gap is called OPEN)

Search, in order: city website + sitemap, Laserfiche public portal,
data.michigan.gov (Socrata), Treasury dashboard, FAC, HUD CPD,
USAspending, EMMA (for bond filings), council packet archive for the
fiscal year. Record where each was checked and when. A gap is
"not located in this pass," never "does not exist," until a FOIA
response says so.

## 7. Output — the gap register

One row per gap: ID, fiscal year, fund, question type, published figure
(with source document + page), decomposed sum, unexplained remainder,
resolving record (specific title, custodian department, date range,
fund/account codes), a FOIA-ready description written to the Michigan
standard ("describes a public record sufficiently to enable the public
body to find it"), priority, status. Published as CSV + a readable
report; the analyzer site renders it as the "What's missing" layer of
the money map, each missing block linking to its register row.

## 8. Feedback loop

When a resolving record is obtained (by anyone, by any route) and
uploaded: ingest it, link it, re-run G2–G8. Its own mentions spawn
child gaps (Rule G4). A gap closes only when its remainder reaches $0
against named components, or the record is formally refused — in which
case the refusal, its cited exemption, and the appeal route become part
of the public record on the site. The register is versioned; closed
gaps stay visible with their closing evidence.

## 9. Non-goals (v1)

- No check-level data the city has never published is *estimated*.
  Missing is shown as missing.
- No allegations. The register states scope, figures, and the deciding
  document — in that order — and nothing about intent.
- No automated FOIA submission. The engine drafts; a person sends.
