# Monroe, MI — City Budget Analyzer

An independent, unofficial, plain-language view of the City of Monroe,
Michigan's income and spending, built only from public records.

**Live site:** https://monroe-mi-budget.jthkhaose.workers.dev/
Served by a free Cloudflare Worker. (It was first deployed to Cloudflare
Pages, but Pages' asset server returns HTTP 500 to any request whose Accept
header contains image/webp — i.e., every real browser. Verified live
Dec 5, 2026; the Worker serves 200 to the same request. The Pages project
`monroe-mi-budget` also exists but the Worker URL is the canonical one.)

## What's here

- `site/index.html` — the whole site, one file, data embedded, no build step
  and no external dependencies.
- `data/fy2025.json` — the verified FY2025 figures behind the site
  (ACFR FY2025 + Federal Audit Clearinghouse), each at the scope its source
  states.
- `docs/` in the companion research folder — the source index, the gap
  engine spec, and the FY2025 gap register this site renders.

## Method

A published total counts as explained only when named pieces sum exactly to
it. Where the pieces stop, the site says so and names the public record that
would finish the decomposition ("What's Missing"). Nothing is estimated;
missing data is shown as missing. Fund statements (modified accrual) are
never mixed with government-wide statements (full accrual) in one figure.

## Key sources

- FY2025 ACFR, Plante & Moran, PLLC, Dec 10, 2025 (monroemi.gov)
- Federal Audit Clearinghouse report 2025-06-GSAFAC-0000388028
- Adopted city budgets FY2020–FY2027 (monroemi.gov)
- USAspending.gov by UEI EL5NR7P8CZ33

## Known data-source issue

Michigan Treasury's F-65 datasets were published through the
data.michigan.gov Socrata API; that endpoint was found migrated to ArcGIS
Hub and not queryable on Dec 5, 2026. Trend data currently comes from the
ACFR statistical section instead. Restoring the F-65 feed is the top
pipeline task.

Not affiliated with the City of Monroe. City EIN 38-6004638.
