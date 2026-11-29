# Report model and renderer ownership audit

Status: draft for RPT-C01 owner review  
Reviewed: 2026-11-28  
Decision scope: architecture, specification, and bounded proofs only

## Outcome

Keep `artifact.json` as the canonical Auditable Reports intermediate and keep
the Python compiler in `auditable-reports` as its current authority. Add no new
general-purpose designer, charting engine, PDF renderer, or cross-target layout
engine in this work.

The preferred direction is sound only after narrowing it:

1. Share named prepared datasets, stable fields, semantic measures, parameters,
   content identity, reading order, provenance, and bounded visualization intent.
2. Use a common logical content definition that can be lowered into the current
   artifact without bypassing its validation or evidence contract.
3. Keep responsive, paginated, spreadsheet, and embedded behavior in explicit
   target profiles. Do not claim pixel, page, worksheet, or interaction parity.
4. Require value parity for the same prepared data and measure identity. Permit
   deliberate presentation differences with declared fallback or error behavior.

This is a model-plus-profiles architecture, not a universal report definition.
RDL and Crystal Reports show the value of first-class groups, repeated regions,
and page sections, but also show that hard-page and soft-page targets diverge.
Power BI demonstrates reusable relationships and context-sensitive measures, but
its filter context is not a prepared-data interchange contract. Vega-Lite is a
useful visualization influence, but its transform and interaction languages are
larger than Auditable Reports needs and would move business logic into renderers.

## Reviewed source revisions

| Authority | Revision | Relevant ownership |
| --- | --- | --- |
| `incursa/auditable-reports` | `afd7f2f55c0ac052bfb18fd1a79e04cf5a2053af` | Report Markdown compiler, canonical artifact, evidence package, interactive-renderer adapter, print extraction, Chart.js materialization, Paged.js pagination, PDF checks |
| `incursa/auditable-reports-vsce` | `8293b28a1849d7b022eb02607101b05286b00ede` | Text-first authoring, pinned compiler copy and provenance, diagnostics, fast editing preview; not final print authority |
| `incursa/charting-gantt` | `c05dfdaa057d1e0e5c7bb1d27865d86320983264` | Source-neutral schedule facts, deterministic schedule calculations, bounded render profile, purpose-built HTML/print renderer |
| `incursa/tabular-dotnet` | `a4eefc7af5a999730568c4dae5b529fa67985f45` | Portable scalar schema, bounded/streaming data movement, execution and publication evidence, table-oriented XLSX output |

The VS Code revision above is `origin/main`, not the separate timeless-docs
worktree revision used during inspection. Tabular was inspected at `origin/main`
for architecture and at the current local branch for the latest XLSX writer;
this audit makes no Tabular changes.

## Current implementation coverage

| Concern | Current authority | Observed contract | Boundary or gap |
| --- | --- | --- | --- |
| Source authoring | `auditable-reports` | Constrained `.report.md` plus data/evidence JSON | Deliberately not a designer or arbitrary layout language |
| Compilation | `auditable-reports` | Python compiler produces `surface: report` artifact | Formal artifact JSON Schema is separately owned backlog work |
| Compiler use in VS Code | `auditable-reports-vsce` | Exact pinned copies plus commit/hash provenance | Duplication is intentional until compiler packaging/ownership is decided |
| Canonical evidence | `auditable-reports` | Sources, bounded snapshot datasets, optional versioned evidence package | File/document provenance is separately owned backlog work |
| Interactive delivery | Installed Data Analytics renderer through local adapter | Portable artifact HTML; artifact remains embedded and canonical | Renderer version is not an ordinary pinned dependency; mobile behavior is renderer-owned |
| Editing preview | `auditable-reports-vsce` | Local webview renders the compiled artifact with bundled Chart.js | Preview is not authoritative pagination and must remain disposable |
| Static print charts | `auditable-reports` | Pinned Chart.js materialization preserves an exact-value table | This is an adapter, not a visualization grammar or semantic layer |
| Pagination/PDF | `auditable-reports` | Script-free HTML, pinned Paged.js, browser/PDF validation | Page geometry, running content, and overflow are target-specific |
| Schedule semantics | `charting-gantt` | Canonical source facts plus deterministic capacity/dependency calculations | Calculation and HTML construction currently coexist in one PowerShell renderer |
| Schedule presentation | `charting-gantt` | Separate render-profile schema controls timeline and page density | Purpose-built timeline geometry should not be forced into a generic chart grammar |
| XLSX generation | `Incursa.Xlsx` and Tabular converters | Sequential streaming worksheets, typed cells, freeze pane, filter, metadata rows, atomic publication | Table-oriented; no report grouping, formulas, charts, print areas, or page header/footer contract |
| Data/schema portability | `tabular-dotnet` | Ordered flat scalar schema, logical identities, constraints, exact values | This is a prepared-data boundary, not a report semantic model |
| Execution evidence | `tabular-dotnet` | Processing, coverage, row count, strategy, effects, and publication facts | Complements report provenance; does not replace report-level evidence |

## Existing task reconciliation

The following ClickUp tasks remain authoritative and are not duplicated by
RPT-C01 through RPT-C05:

| Existing task | Preserved ownership |
| --- | --- |
| [Decide canonical compiler ownership between auditable-reports and auditable-reports-vsce](https://app.clickup.com/t/86bcgjazx) | Decide packaging/synchronization ownership. The report-model work consumes the current compiler boundary and does not choose a new owner. |
| [Publish and enforce a versioned artifact JSON Schema](https://app.clickup.com/t/86bcgjadc) | Formalize the current artifact and compatibility policy. Draft logical-model files must not masquerade as that schema. |
| [Validate artifact block references and source parity](https://app.clickup.com/t/86bcgja9f) | Strengthen current artifact validation. Any prototype lowering should use and expose those checks when available. |
| [Support first-class file and document provenance for widgets](https://app.clickup.com/t/86bcgjakp) | Add bounded non-SQL provenance to the canonical contract. The report-model work references provenance IDs but does not redesign their shape. |
| [Resolve the 390px mobile overflow in the owning renderer](https://app.clickup.com/t/86bcgjb37) | Fix renderer CSS and regression coverage. A responsive proof may detect the problem but must not fork the renderer to hide it. |

The current artifact and compiler remain the compatibility gate. Draft model
translation must either produce a valid current artifact or report an explicit
unsupported capability. It must not create a second canonical artifact.

## Established model findings

### RDL and paginated processing

Microsoft documents RDL as an XML report definition containing both data
retrieval and layout. The SSRS processing pipeline compiles expressions, runs
datasets and combines them with layout, then asks a rendering extension to fit
content to pages or export formats. Its tablix/group model includes page breaks,
keep-together intent, repeated headers, page headers/footers, and scoped
expressions.

The important warning is renderer variance. Microsoft explicitly distinguishes
soft-page renderers (HTML, Word, Excel) from hard-page renderers (PDF, image,
print). They apply different width, margin, growth, keep-together, clipping, and
pagination rules. That is direct evidence against one geometry definition for
all Auditable Reports targets.

Primary references:

- [Report Definition Language](https://learn.microsoft.com/en-us/sql/reporting-services/reports/report-definition-language-ssrs)
- [Reporting Services report processing stages](https://learn.microsoft.com/en-us/sql/reporting-services/reports/reporting-services-reports-ssrs)
- [Rendering behaviors](https://learn.microsoft.com/en-us/sql/reporting-services/report-design/rendering-behaviors-report-builder-and-ssrs)
- [Repeat tablix headers](https://learn.microsoft.com/en-us/sql/reporting-services/report-design/display-row-and-column-headers-on-multiple-pages-report-builder-and-ssrs)

Adopt the separation of compilation, processing, and rendering plus first-class
repeat/group/page intent. Do not adopt the entire RDL surface, expression
language, designer coordinate system, or renderer-specific quirks.

### Crystal Reports sections

Crystal Reports uses report header/footer, page header/footer, detail, and
group header/footer sections. Detail repeats per record; group sections bind to
group scope; report and page footers naturally host totals and page values. Its
section expert exposes keep-together and multi-column behaviors. Export options
for Excel demonstrate that page sections, page breaks, formatting, group
outlines, and formulas need target-specific choices.

Primary references:

- [SAP Crystal Reports 2025 User Guide](https://help.sap.com/doc/37c8938b12384f399940e22b7315979f/2025/en-US/cr2025_usergde_en.pdf)
- [Report sections](https://help.sap.com/docs/SAP_CRYSTAL_REPORTS/dfc124becfa845ffa91b1e717b20e3ec/477342706e041014910aba7db0e91070.html)
- [Section keep-together behavior](https://help.sap.com/docs/SAP_CRYSTAL_REPORTS/dfc124becfa845ffa91b1e717b20e3ec/477eec3d6e041014910aba7db0e91070.html)
- [Crystal export formatting options](https://help.sap.com/docs/SAP_BUSINESSOBJECTS_BUSINESS_INTELLIGENCE_PLATFORM/baaf5c869e824d07ab0109e7b093348e/46ee21ea6e041014910aba7db0e91070.html)

Adopt explicit report/page/group/detail scopes as conceptual vocabulary. Avoid
section-coordinate authoring, implicit evaluation timing, and formulas whose
meaning changes because a field was moved to another section.

### Power BI semantic models

Power BI separates a reusable model of fact/dimension tables, relationships,
hierarchies, and measures from report visuals. Relationships propagate filter
context; measures recalculate under user interaction. This supports reusable
business meaning, but it is not identical to a prepared report snapshot.

Primary references:

- [Star schema guidance for Power BI semantic models](https://learn.microsoft.com/en-us/power-bi/guidance/star-schema)
- [Model relationships and filter propagation](https://learn.microsoft.com/en-us/power-bi/transform-model/desktop-relationships-understand)
- [Measures in Power BI Desktop](https://learn.microsoft.com/en-us/power-bi/transform-model/desktop-measures)

Adopt stable measure identity, display metadata, relationships documented at
the preparation boundary, and consistent filter semantics. Do not embed DAX,
DirectQuery, relationship inference, or an interactive query engine into the
Auditable Reports artifact. Auditable outputs need reviewed, bounded values and
their exact evaluation context.

### Vega-Lite visualization grammar

Vega-Lite separates named or inline tabular data, marks, semantic field types,
encoding channels, scales, composition, and selection parameters. It is a strong
model for reusable visualization intent and accessible descriptions.

Vega-Lite also includes calculations, aggregation, binning, window operations,
regression, density, lookup, pivot, stack, and interaction state. Importing that
surface would create a second preparation engine and materially increase the
security and parity burden.

Primary references:

- [Vega-Lite overview and specification](https://vega.github.io/vega-lite/docs/)
- [Data and named datasets](https://vega.github.io/vega-lite/docs/data.html)
- [Encoding channels](https://vega.github.io/vega-lite/docs/encoding.html)
- [Transforms](https://vega.github.io/vega-lite/docs/transform.html)
- [Selection parameters](https://vega.github.io/vega-lite/docs/selection.html)

Adopt only a versioned, allow-listed influence: prepared dataset reference,
mark family, field/type/channel bindings, format/unit metadata, sort intent,
scale hints, accessible title/description, and textual fallback. Reject or
precompute transforms and treat interactions as optional profile enhancements.

## Recommended model boundaries

```text
source extracts and queries
        |
        v
prepared-data package
  - named bounded datasets
  - stable fields and logical identities
  - parameter values and evaluation context
  - exact measures/group summaries/bins
  - source and execution evidence
        |
        v
logical report content
  - reading order and stable block IDs
  - narrative and evidence references
  - metric/table/visualization bindings
  - repeat/group intent and aggregate references
  - accessible text alternatives
        |
        +-------------------------------+
        |                               |
        v                               v
responsive/interactive profile    paginated profile
  - reflow and scrolling            - page geometry and margins
  - optional filters/drilldown       - repeated running content
  - live selection state             - keep/break/orphan policy
  - virtualized/limited detail        - deterministic typography
        |                               |
        +---------------+---------------+
                        |
        +---------------+---------------+
        |                               |
        v                               v
spreadsheet profile              embedded-app profile
  - sheets/tables/outlines         - host navigation and actions
  - freeze/filter/formulas policy   - sandbox/trust and theming
  - cell types and widths           - compact/full presentation
```

Prepared data owns business calculations. A renderer may compute only display
geometry, pagination, ordinal row/page position, and formatting from an exact
value. A subtotal in report content therefore references a prepared measure or
group-summary row; a renderer must not silently sum visible rows and call the
result the same measure.

## Cross-target capability matrix

| Capability | Share in logical content | Responsive HTML | PDF/paginated HTML | Excel | Embedded app |
| --- | --- | --- | --- | --- | --- |
| Dataset/field/measure identity | Yes | Same exact values | Same exact values | Same exact values/cell types | Same exact values |
| Source/provenance links | Yes | Links/details panel | Footnotes/end matter/links | Metadata sheet or columns | Host details/action |
| Narrative and reading order | Yes | Reflow | Flow across pages | Dedicated sheet/cells; reduced fidelity | Reflow/host components |
| Metrics | Yes | Cards or compact list | Cards/table | Cells/table | Host-native cards |
| Tabular columns, groups, summary references | Yes | Sticky headers, scroll/reflow | Repeated headers, keep/break rules | Tables/outlines/subtotal rows | Grid/list |
| Visualization field encodings | Bounded subset | Interactive or SVG/canvas | Static vector/raster plus semantic table | Native chart only by explicit adapter; otherwise data table/image | Host-native or web visual |
| Sorting | Initial stable order can be shared | User sort is interaction state | Fixed evaluated order | Filter/sort enabled by profile | Host interaction |
| Filters and parameters | Named definitions and evaluated values | Optional controls | Printed evaluated values only | Filter cells/tables by profile | Host controls |
| Drilldown/cross-filter | No portable state | Optional | Unsupported or link appendix | Outline/hyperlink only | Optional host action |
| Page size/margins/page numbers | No | Not applicable | Required target profile | Page setup is Excel-specific | Not applicable |
| Running headers/footers | Semantic roles only | Sticky/section context | Required target profile | Header/footer fields or repeated rows by profile | Host chrome |
| Keep-together/widow/orphan rules | Intent may be shared | Advisory | Enforced when physically possible | Mostly not applicable | Advisory |
| Column widths/row heights | Semantic role only | CSS/grid profile | Physical units profile | Character/cell units profile | Host layout |
| Typography and font embedding | Token names may be shared | Web/local fonts | Pinned local font files and metrics | Workbook font names, substitution possible | Host fonts |
| Pagination | No | Continuous/virtual | Target-specific and deterministic | Worksheet/page-break policy | Continuous/virtual |

“Unsupported” must be explicit. A profile may choose `error`, `omit-with-note`,
`static-fallback`, `table-fallback`, or `host-action`. Silent omission and
renderer-specific recalculation are not acceptable.

## Compatibility strategy

1. The first proof is a draft logical source that lowers into the current
   artifact; the generated current artifact remains the only canonical report.
2. Draft files use an experimental version marker and live outside shipped
   authoring assets until owner review.
3. Existing `.report.md`, direct artifacts, examples, and renderer consumers
   continue unchanged.
4. New visualization intent is translated to existing chart objects only when
   it is lossless. Unsupported encodings fail before rendering.
5. Paginated proofs use the existing print extraction, Chart.js, Paged.js, and
   PDF checks. Responsive proofs use the installed shared renderer.
6. Excel proofs use Tabular/Incursa.Xlsx as a target adapter and do not make it
   depend on the report model.
7. Formal artifact schema/versioning, compiler ownership, provenance changes,
   and mobile renderer fixes remain gated by their existing tasks.

## Draft requirements derived from the audit

- A prepared-data package must identify every dataset, field, value type,
  source, evaluation time/cutoff, parameter value, and semantic measure used by
  report content.
- A logical block must have a stable ID, accessible title/description where
  applicable, ordered content position, dataset/measure bindings, and explicit
  target capability requirements.
- A repeatable table must distinguish detail rows, group keys, group header
  content, prepared subtotal references, report totals, and stable initial sort.
- A visualization must bind prepared fields and cannot contain calculate,
  aggregate, bin, regression, density, lookup, pivot, or window transforms.
- Each profile must declare capability handling and target-specific layout.
- The same prepared measure ID and evaluated parameter set must yield the same
  exact value in every output; display rounding may differ only when declared.
- Print must verify page geometry, page count, repeated running content,
  overflow, and semantic table fallback.
- Responsive output must verify bounded widths at 390 px and 1280 px without
  treating a local CSS fork as a renderer fix.
- Spreadsheet output must preserve typed values, stable row order, headers,
  source metadata, and group/summary distinction; visual parity is not required.

## Verification plan and remaining blockers

RPT-C01 is complete when this audit is reviewed against the cited revisions and
the linked ownership tasks. Subsequent proofs should record:

- deep-equal artifact fixtures for deterministic lowering;
- negative tests for unsupported transforms, missing fields/measures, and
  target capability failures;
- current repository validation;
- renderer receipts and responsive viewport evidence;
- PDF page geometry, page count, repeated headers/footers, and overflow checks;
- XLSX typed-cell, worksheet, freeze/filter, and group/subtotal checks.

Remaining review blockers:

1. Owner approval of the narrowed model-plus-profiles boundary.
2. Decision on whether an experimental logical source belongs in this repository
   or a separate package after the proof; the proof assumes this repository.
3. The existing artifact-schema and compiler-ownership tasks must resolve before
   any draft logical model becomes a supported authoring contract.
4. The existing mobile-overflow task remains responsible for production 390 px
   behavior even if the proof detects or documents the defect.
5. No production Excel report adapter exists; a proof must remain bounded to a
   synthetic fixture and current table-oriented XLSX capabilities.
