# Report model adoption plan

Status: draft for RPT-C05 owner review

## Recommendation

Adopt the proposed direction as a staged translation architecture, not as a
universal report format:

1. reusable domain semantic models may prepare data and measures;
2. an evaluated prepared-data package freezes the values, parameters, sources,
   and status used by a report run;
3. a small logical report definition binds prose, prepared measures, tables,
   groups, and visualization intent;
4. capability-checked compilers lower that definition to the current Auditable
   Reports artifact; and
5. responsive, paginated, spreadsheet, and embedded profiles own their physical
   behavior.

Do not make responsive geometry, physical pagination, Excel workbook behavior,
or host interaction portable. Do not adopt RDL, Crystal Reports, Power BI, or
Vega-Lite as the canonical contract. Their useful ideas are inputs to the
bounded model, not dependencies on their full execution semantics.

## Decisions from RPT-C01 through RPT-C04

| Decision | Rationale | State |
| --- | --- | --- |
| Keep current `artifact.json` canonical | Preserves evidence, source, block, and generated-output contracts | Proposed for continued use; no schema change in this series |
| Keep prepared values upstream | Prevents renderer-specific business calculations and inconsistent totals | Proved by fixture and compiler rejection tests |
| Share content identity and visualization intent | Supports consistent narrative, measures, sources, and exact-value alternatives | Proved for narrative, metrics, tables, and bounded charts |
| Split presentation profiles | Physical page flow, continuous responsive flow, workbook structure, and host interaction have incompatible constraints | Proved by the interactive-table-to-print boundary |
| Lower unsupported logical constructs | Four explicit groups lower to current narrative, metric-strip, and table blocks | Proved without adding a new artifact region type |
| Keep chart scope bounded | Bar, line, scatter, and prepared-bin histogram cover the proof; arbitrary transforms and multiple series remain unsupported | Proved by positive and rejection tests |
| Reuse Paged.js and Chart.js | Existing pinned adapters satisfy the bounded paginated proof | Verified on a 10-page PDF |
| Treat the 390 px failure as renderer-owned | Avoids a second CSS/rendering fork | Recorded against the existing mobile-overflow task |

The proposed ADR in `docs/decisions/0014-common-content-target-profiles.md`
records these boundaries without accepting a production migration.

## Existing ownership tasks remain authoritative

This plan consumes, and does not replace, the following backlog:

| Existing task | Required outcome before production adoption |
| --- | --- |
| [Canonical compiler ownership](https://app.clickup.com/t/86bcgjazx) | Choose package and synchronization authority between Auditable Reports and the VS Code extension |
| [Versioned artifact JSON Schema](https://app.clickup.com/t/86bcgjadc) | Establish compatibility rules for any new compiler output |
| [Artifact block/source parity](https://app.clickup.com/t/86bcgja9f) | Enforce reference integrity in the canonical artifact |
| [File/document provenance](https://app.clickup.com/t/86bcgjakp) | Define bounded provenance beyond SQL-oriented sources |
| [390 px renderer overflow](https://app.clickup.com/t/86bcgjb37) | Repair and regress the owning responsive renderer |

RPT-C01 through RPT-C05 should close as an architecture/proof chain. They must
not spawn replacement tasks for those five owners.

## Target responsibility matrix

| Concern | Shared | Responsive HTML | PDF/paginated | Excel | Embedded app |
| --- | --- | --- | --- | --- | --- |
| Report/block identity and reading order | Yes | Consume | Consume | Map to sheet/range identity | Consume |
| Prepared rows, measures, groups, sources | Yes | Consume | Consume | Consume as typed cells/metadata | Consume |
| Exact-value chart alternative | Yes | Accessible table | Retained table | Data range/table | Accessible table |
| Chart intent and x/y bindings | Bounded | Interactive chart adapter | Static chart adapter | Native chart only when semantics match | Host adapter |
| Business transforms/aggregations | No renderer | No | No | No formulas as hidden business logic | No |
| Continuous layout and table scrolling | No | Owns | Not applicable | Not applicable | Host owns |
| Page size, margins, running content, breaks | No | Not applicable | Owns | Optional print settings | Not applicable |
| Workbook sheets, tables, outlines, freeze panes | No | Not applicable | Not applicable | Owns | Not applicable |
| Sorting/filtering state | Evaluated order/parameters shared | May offer reversible UI state | Fixed | Native UI may be enabled | Host owns |
| Theme, navigation, sandbox, commands | No | Renderer/host | Build profile | Workbook profile | Host owns |

## Phased adoption

### Phase 0 - close compatibility prerequisites

Owners complete or explicitly disposition the compiler, schema, parity,
provenance, and mobile tasks above. Add no new public syntax during this phase.
The RPT proof remains under `prototypes/common-report-model` and is not packaged.

Exit gate:

- one named compiler authority;
- one versioned artifact schema and compatibility policy;
- artifact source/block validation enabled in repository checks; and
- responsive 390 px regression owned and passing or formally excluded.

### Phase 1 - internal experimental compiler

Move the draft logical/prepared-data validation behind an explicitly
experimental command in `auditable-reports`. It may only emit a valid current
artifact or a structured unsupported-capability error. Keep `.report.md` and
direct artifact workflows supported.

Exit gate:

- golden lowering fixtures;
- deterministic byte-for-byte outputs where timestamps are fixed;
- rejection tests for renderer-side transforms, unsupported capabilities,
  unresolved sources, and invalid evaluation context;
- artifact validator and evidence builder pass; and
- no package publication.

### Phase 2 - one real report migration

Select one existing Auditable Reports report with reviewed source data and both
interactive and PDF consumers. Reproduce it through the experimental logical
definition. Compare current and experimental artifacts at the block, source,
dataset, and value levels. Keep the existing path as rollback.

Do not start with Gantt. Its schedule calculations and specialized landscape
appendix make it a poor first compatibility specimen.

Exit gate:

- business owner accepts exact values and reading order;
- paginated owner accepts page behavior;
- responsive owner accepts desktop and mobile behavior;
- evidence package retains source identities, checks, and output hashes; and
- migration requires no artifact-schema exception.

### Phase 3 - VS Code authoring integration

After compiler ownership resolves, make Auditable Reports VS Code invoke or
consume the authoritative compiler instead of growing another semantic
implementation. Its webview remains a fast editing preview, not PDF authority.
Expose capability errors and profile warnings at the source location.

Exit gate:

- pinned compiler provenance or a reviewed package contract;
- compiler conformance fixtures shared between repositories;
- extension preview artifact deep-equals command-line compiler output; and
- no renderer-only business calculations.

### Phase 4 - Excel and embedded adapters

Build adapters only after a consumer is named.

For Excel, use Tabular/Incursa.Xlsx for typed streaming rows, schema fidelity,
freeze panes, filters, metadata, and atomic publication where those existing
features apply. Add report-specific worksheet grouping, outlines, native charts,
or print setup only in a spreadsheet profile. Do not turn Tabular into the
logical report compiler.

For embedded applications, reuse the current artifact/reader boundary. Define a
host capability handshake for supported blocks, interactions, trust, theming,
and source actions. Do not put application navigation or commands in the shared
logical definition.

Exit gate:

- exact prepared values reconcile across targets;
- target-specific features have target-specific tests;
- unsupported requests fail rather than silently degrade; and
- artifact and publication evidence identify the adapter and output hash.

### Phase 5 - Gantt compatibility experiment

Separate Charting Gantt's schedule calculations from its renderer in a bounded
experiment. Export the evaluated schedule rows, grouping, milestones, date
window, and source metadata as prepared data. Express reusable narrative and
tables through the logical definition. Keep timeline geometry, dependency
routing, holiday shading, scale selection, and specialized landscape appendix
in a Gantt/paginated profile until a second consumer proves portability.

Exit gate:

- schedule output matches the current Gantt fixture;
- no change to accepted schedule calculation semantics;
- current specialized output remains available as rollback; and
- no generic charting engine is introduced.

## Library and model choices

- Retain Paged.js 0.4.3 for the current paginated boundary while its overflow,
  running-content, and repeated-header checks remain effective.
- Retain Chart.js 4.5.1 for current static bar/line/scatter/pie materialization.
- Use Vega-Lite concepts only for bounded field/encoding vocabulary. Do not
  import its transform graph, composition algebra, or selection runtime until a
  concrete report requires them and the audit/evidence story is defined.
- Treat Power BI star-schema measures as an upstream semantic source. Export an
  evaluated snapshot with parameter/filter context; do not make a live semantic
  model the report artifact.
- Do not implement RDL or Crystal import/export. Their section, grouping, and
  page semantics inform the paginated profile, but compatibility would require
  a separate migration program and renderer qualification.
- Evaluate a dedicated PDF renderer only if Paged.js fails a named production
  requirement after a minimal reproduction and owner review.

## Verification and evidence matrix

| Layer | Required checks | Evidence |
| --- | --- | --- |
| Prepared data | Schema, types, null policy, stable row/group IDs, evaluated parameters, cutoff/status | Prepared package hash and validation result |
| Logical definition | Capability negotiation, source references, block identity, text alternative, no transforms | Compiler diagnostics and fixture tests |
| Artifact lowering | Current schema, block/item/source parity, deterministic output | Artifact hash and conformance diff |
| Responsive | 390/1280 viewport, table containment, reading order, accessible alternative | Browser measurements and screenshots |
| Paginated | Page boxes, overflow, repeated headers, running title/footer, all rows, script/remote-resource absence | Paged HTML check, PDF hash, rendered-page inspection |
| Excel | Typed cells, group/subtotal reconciliation, filter/freeze state, sheet naming, atomic publication | Workbook inspection and publication receipt |
| Embedded | Supported-capability handshake, host isolation, theme/accessibility, source actions | Host integration tests |

The RPT-C04 proof currently provides 11 compiler tests, a passing repository
report checker, 10 PDF pages, 112/112 project IDs, 20 repeated physical table
headers, and 1280 px responsive containment. It also provides negative evidence:
the installed Data Analytics delivery adapter is missing its expected script,
and the materialized baseline overflows at 390 px. Those are adoption blockers,
not proof success hidden behind a new renderer.

## Review gates and rollback

The following require explicit owner review:

- accepting ADR 0014;
- changing the canonical artifact schema;
- selecting compiler packaging/ownership;
- making the experimental logical definition public;
- replacing Chart.js, Paged.js, or the shared responsive renderer;
- changing Gantt schedule semantics;
- publishing any package; or
- removing an existing `.report.md`, direct-artifact, or specialized Gantt path.

Every migration keeps the existing route until value reconciliation, target
validation, artifact/evidence checks, and business acceptance pass. A failed
capability check returns to the current route; it does not trigger silent
fallback or lossy output.
