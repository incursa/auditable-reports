# Draft responsive and paginated presentation profiles v0

Status: experimental; RPT-C04 bounded proof
Fixture: `prototypes/common-report-model/fixtures/delivery-operations`

## Result to prove

The responsive and paginated editions consume deep-equal logical content,
prepared datasets, exact measures, source records, and block ordering. They are
not required to share geometry or interaction behavior.

The realistic synthetic report contains 112 detail rows, four logical groups,
prepared subtotals, a regional comparison, and explanatory narrative. Each
group expands into a heading, subtotal metric strip, and 28-row table. This
bounded expansion preserves the current artifact instead of adding an unreviewed
dynamic region to it.

## Shared invariants

- Same generated timestamp, cutoff, parameter values, sources, and data status
- Same exact portfolio and group measures
- Same prepared detail rows and row order
- Same chart field bindings and semantic table alternative
- Same stable content/block identity and reading order
- Same source IDs on every quantitative block
- No target-side business aggregation, filtering, binning, or null coercion

Only `reportConfig` may differ during profile compilation.

## Responsive profile

The responsive edition uses the installed shared Data Analytics renderer. The
proof requires:

- a valid portable-artifact renderer receipt;
- the complete report title, metrics, chart/table alternative, all four groups,
  all 112 project rows, and sources in the rendered artifact payload;
- usable page width at 390 px and 1280 px;
- wide tables contained by a scroll/reflow affordance instead of expanding the
  document viewport; and
- no local renderer fork.

The existing 390 px mobile-overflow ClickUp task remains the production owner.
If the shared renderer fails this proof, RPT-C04 records the failure and does not
patch generated HTML.

## Paginated profile

The paginated edition uses the existing Auditable Reports print pipeline:

1. render the same current artifact;
2. create script-free print HTML;
3. materialize the prepared comparison with pinned Chart.js;
4. paginate with pinned Paged.js; and
5. create and validate the PDF.

Required behavior:

- Letter landscape geometry on every PDF page;
- more than one page;
- report title/running header and page footer on every page;
- sequential page numbers;
- table headers repeated after a physical split;
- group heading and prepared subtotal placed before its detail table;
- an oversize 28-row group may split, because keep-together is physically
  impossible, but it must retain group context and repeated columns;
- no horizontal content overflow beyond the page area;
- chart exact-value table retained; and
- no remote resources or executable scripts in paginated output.

## Why the profiles differ

Responsive HTML can use continuous vertical flow, viewport-relative width,
horizontal table scrolling, sticky context, and optional interaction. A fixed
page cannot scroll and must resolve width, running content, page breaks, and
font metrics before delivery.

Therefore these properties are not shared:

| Responsive | Paginated |
| --- | --- |
| Minimum viewport width | Physical page size and orientation |
| Horizontal scrolling/reflow | Horizontal overflow error |
| Sticky header/group context | Repeated table/page header |
| Optional live sort/filter | Fixed evaluated order and parameter values |
| Continuous document | Page-break and keep-together policy |
| Host/browser fonts | Pinned local print fonts and PDF metrics |

The shared logical model can carry intent such as “group context remains
available” or “keep together when possible,” but enforcement belongs to the
target profile and is verified in its output.

The bounded proof makes that distinction concrete. The interactive runtime
paginates a growing table in the UI and initially exposes only the active table
page to print. The proof-only paginated adapter therefore expands the prepared
rows and emits small physical table fragments with an explicit header on every
fragment before Paged.js runs. That is target-specific lowering, not shared
logical content and not a proposed general renderer.

## Excel and embedded projections

The same fixture includes spreadsheet and embedded profiles to prove capability
negotiation, not rendering.

For Excel, portable content includes typed rows, group IDs/order, prepared
subtotals, source metadata, and chart table data. Worksheet names, outlines,
freeze panes, filters, formulas, native charts, print areas, widths, and page
headers remain spreadsheet-profile concerns.

For embedded apps, portable content includes blocks, prepared values,
visualization bindings, text alternatives, and source-action identity. Host
navigation, theming, compact layout, sandbox/trust, and live interaction remain
embedded-profile concerns.

## Evidence record

The verification script/tests record these machine-checkable facts:

- profile content deep equality excluding `reportConfig`;
- 112 unique project rows and four group tables;
- each group subtotal equals its prepared summary row, checked by the fixture
  generator test rather than recalculated in a renderer;
- all artifact block/item references resolve;
- renderer/checker success;
- PDF page count and page boxes;
- repeated running title/footer counts equal page count;
- repeated table header evidence after page splits; and
- responsive 390 px/1280 px viewport measurements when a compatible browser is
  available.

This is proving evidence, not a compatibility guarantee. Adoption remains
subject to RPT-C05 and owner review.

Observed proof result on 2026-11-28:

- 10-page Letter landscape PDF;
- all 112 unique prepared project rows present;
- 20 explicit physical table headers across four growing tables;
- running title on pages 2-10 and sequential page footers;
- pinned Chart.js and Paged.js checks passed with remote requests blocked;
- 1280 px responsive document width passed; and
- 390 px responsive document width failed (`792 px` scroll width for a
  `390 px` viewport), while all four tables exposed local scroll containers.

The 390 px failure remains assigned to the existing mobile-overflow task. This
proof records it and does not create a second renderer fix.

## Connected renderer qualification limit

At verification time, `render_report.py` must first attempt the installed Data
Analytics plugin. If the plugin no longer ships the expected
`deliver_portable_artifact.mjs`, that is a renderer-distribution failure, not a
reason to implement another renderer. The proof can use the exact portable
reader runtime already committed in the project-health baseline to materialize
the new artifact in a blocked-network browser. Evidence must label that result
`materialized-baseline`; it does not establish compatibility with an absent
current plugin delivery script.
