# Draft common report model v0

Status: experimental; not a supported authoring or artifact contract  
Scope: RPT-C02 bounded proof  
Depends on: `docs/report-model-audit.md`

## Purpose

This draft tests whether one logical report content definition can bind to one
reviewed prepared-data package and be consumed by distinct presentation
profiles. It deliberately compiles into the existing `artifact.json` contract.
It does not replace Report Markdown, define a second canonical artifact, or
freeze a schema.

The draft is successful if:

- content identity, reading order, prepared values, semantic measure identity,
  source references, and accessible alternatives are reusable;
- page geometry, responsive behavior, spreadsheet organization, and embedded
  host actions remain explicit profile concerns;
- unsupported features fail before rendering or use a declared fallback; and
- the responsive and paginated artifacts contain equal logical content and
  exact metric values even when their layout settings differ.

## Non-goals

- A general-purpose report designer or coordinate system
- An expression, query, transformation, or business-rule language
- A general charting engine or a replacement for Chart.js/Vega-Lite
- A PDF renderer or replacement for Paged.js/browser PDF output
- A spreadsheet engine or replacement for Incursa.Xlsx
- A stable public JSON Schema before the existing artifact-schema task
- Compiler ownership changes between Auditable Reports and the VS Code extension

## Layered contract

### 1. Prepared-data package

The prepared-data package contains reviewed values, not executable retrieval or
calculation instructions:

```json
{
  "packageVersion": "report-prepared-data.draft-0",
  "generatedAt": "2026-11-28T20:00:00Z",
  "status": "complete",
  "parameterValues": {
    "as_of_date": "2026-11-28",
    "portfolio": "Synthetic delivery portfolio"
  },
  "datasets": {
    "summary": [{ "budget": 2500000, "forecast": 2630000 }]
  },
  "measures": {
    "forecast_total": {
      "dataset": "summary",
      "field": "forecast",
      "label": "Forecast",
      "format": "currency",
      "unit": "USD",
      "evaluationContext": ["as_of_date", "portfolio"]
    }
  },
  "sources": [
    {
      "id": "delivery_snapshot",
      "label": "Reviewed synthetic delivery snapshot",
      "path": "prepared-data.json",
      "cutoff": "2026-11-28",
      "description": "Prepared fixture; no production claims."
    }
  ]
}
```

`measures` are named references to already evaluated values. They cannot contain
formulas. A producer may calculate them with SQL, Tabular logical plans, code,
or another reviewed semantic model, but the prepared package records only the
result location, display metadata, and evaluation context needed to interpret
the value.

The package may include prepared group-summary, bin, rank, or running-total
datasets. A renderer must not recreate them from displayed rows.

### 2. Logical report content

The logical definition supplies identity and reading order:

```json
{
  "modelVersion": "common-report-model.draft-0",
  "id": "delivery-health",
  "title": "Delivery health",
  "description": "Synthetic architecture proof.",
  "content": [
    {
      "id": "executive_summary",
      "kind": "narrative",
      "markdown": "## Executive Summary\n...",
      "sourceId": "delivery_snapshot"
    },
    {
      "id": "summary_metrics",
      "kind": "metrics",
      "measureIds": ["forecast_total"],
      "sourceId": "delivery_snapshot"
    }
  ],
  "profiles": { "...": "target-specific definitions" }
}
```

Every content item has a stable ID. The draft kinds are:

| Kind | Shared meaning | Lowering in the bounded proof |
| --- | --- | --- |
| `narrative` | Markdown, reading order, optional source | Current `markdown` block |
| `metrics` | Ordered prepared measure references | Current cards plus `metric-strip` block |
| `table` | Dataset, semantic columns, stable sort, optional prepared group references | Current table when lossless; grouped proof expands explicit content sections |
| `visualization` | Bounded mark and prepared field encodings with text/table alternative | Added only in RPT-C03 |
| `figure` | Reviewed local figure, alternative text, caption, source | Existing compiler-owned figure vocabulary; not implemented by this proof script |

The model contains no arbitrary HTML, CSS, JavaScript, SQL, DAX, Vega
expressions, Chart.js options, or spreadsheet formulas.

### 3. Presentation profiles

A profile identifies one target and declares how target-specific behavior is
handled. The target names in the draft are:

- `responsive-html`
- `paginated`
- `spreadsheet`
- `embedded-app`

Every profile has:

- `capabilities`: allow-listed logical capabilities accepted by the profile;
- `unsupported`: one of `error`, `omit-with-note`, `static-fallback`,
  `table-fallback`, or `host-action`;
- target layout properties whose meaning is confined to that target; and
- optional versioned overrides by stable block ID.

Profile overrides must never change a dataset, measure, parameter value, source,
or logical ordering. A profile can change presentation (for example a table
density or a visualization fallback) but cannot redefine content.

## Parameters and evaluation context

Logical parameter definitions describe the allowed type, label, and whether a
value is required. Evaluated values live in the prepared package. Interactive
targets may expose controls only when they can request or select an already
reviewed prepared state. The draft does not define live query execution.

Paginated and spreadsheet outputs must display or preserve the evaluated
parameter values used for the edition. A printed report cannot contain an
active filter state; it contains the resolved value and its effective date.

## Tables, repetition, and aggregate scope

A complete grouped-table design requires these separate concepts:

- `detailDataset`: exact rows at a declared grain;
- `rowKey`: stable identity fields;
- `columns`: field, label, semantic type/role, format/unit, and accessibility;
- `initialSort`: deterministic prepared order or a stable field order;
- `groups`: ordered group keys and header content;
- `groupSummaryDataset`: prepared summary rows keyed by group;
- `reportSummaryDataset`: prepared report total rows;
- `repeat`: detail-region intent, not a renderer loop expression; and
- `emptyBehavior`: explicit empty group/report behavior.

Aggregate scope is identified by a prepared measure or summary row. The
renderer may look up a summary by stable group key; it may not calculate the
business subtotal from the rows that happen to fit on a page or remain after an
interactive filter.

RPT-C04 proves grouping by expanding explicit group content from prepared
datasets into current artifact blocks. That is intentionally less general than
adding group semantics to the canonical artifact before owner review.

## Pagination profile

Paginated behavior is target-specific because it depends on physical geometry,
font metrics, and renderer rules. The draft profile can express:

```json
{
  "target": "paginated",
  "page": {
    "size": "Letter",
    "orientation": "landscape",
    "margins": "renderer-default"
  },
  "runningContent": {
    "header": "report-title-and-group-context",
    "footer": "as-of-and-page-number"
  },
  "tables": {
    "repeatHeader": true,
    "keepGroup": "if-possible",
    "oversizeGroup": "split-with-repeated-header",
    "horizontalOverflow": "error"
  },
  "typography": {
    "policy": "pinned-local-fonts",
    "substitution": "error"
  }
}
```

`keepGroup: if-possible` is an intent, not an absolute promise: a group larger
than the usable page area must split. Repeated headers and running content are
verified in the output rather than inferred from the definition.

Page numbers, page count, margins, physical units, running headers/footers,
widow/orphan policy, horizontal overflow, and font embedding cannot be made
portable to responsive HTML.

## Responsive/interactive profile

The responsive profile owns reflow and interaction:

```json
{
  "target": "responsive-html",
  "viewport": { "minimumWidthPx": 390 },
  "tables": {
    "wideBehavior": "horizontal-scroll",
    "stickyHeader": true,
    "groupContext": "inline"
  },
  "interactions": {
    "sort": "optional",
    "filter": "optional-reviewed-states-only",
    "drilldown": "optional-source-link"
  }
}
```

Sort/filter/drilldown state is target state, not a change to canonical prepared
values. If an interaction changes a displayed aggregate, that value must have a
defined semantic measure/evaluation path; this draft proof does not implement
that query path.

## Spreadsheet profile

Excel is a data-oriented presentation target, not a paginated HTML facsimile.
Its profile owns worksheet names, table names, typed cell formats, freeze panes,
filters, outlines, subtotal-row placement, print area, and workbook metadata.

The preferred first adapter emits:

- a `Report` or `Summary` sheet for title, parameters, metrics, and narrative;
- one or more typed detail sheets for growing tables;
- prepared group subtotal rows or outline levels;
- a `Sources` sheet containing provenance and cutoff metadata; and
- no formulas unless an explicit formula policy and parity test are approved.

The current Incursa.Xlsx writer already provides streaming rows, typed cells,
freeze panes, filters, title/description rows, and atomic publication. It does
not yet provide report groups, outlines, charts, formulas, print areas, or page
headers/footers, so those features require either bounded additions there or a
different adapter decision. They must not leak into logical report content.

## Embedded application profile

Embedded rendering owns host navigation, theming, sandbox/trust rules, compact
versus full display, and permitted actions. It can consume the same artifact or
logical content, but host actions such as opening a source record are not PDF or
Excel features. The profile must declare each host-only action and its fallback.

## Capability and fallback policy

The proof validates each block's `requires` list against the selected profile.
Supported capability names begin with a family such as:

- `content.narrative`
- `content.metrics`
- `table.basic`
- `table.grouping`
- `table.prepared-subtotals`
- `visual.bar`
- `visual.line`
- `visual.point`
- `interaction.sort`
- `interaction.filter`
- `pagination.running-content`

The bounded compiler implements `error` only. Later adapters may implement a
declared fallback, but must add an evidence note naming the changed behavior.
Silent omission is never valid.

## Output parity

Parity is defined at three levels:

1. **Value parity:** identical exact prepared values for the same dataset,
   measure, parameter set, and cutoff. Required for every target.
2. **Content parity:** stable logical block IDs and reading order. Required
   unless a profile declares an omission/fallback with a visible note.
3. **Presentation parity:** visual or geometric similarity. Not required across
   target families; verified only within a target's compatibility version.

The proof's responsive and paginated compilations must have deep-equal
`manifest`, `snapshot`, `sources`, and evidence. Only `reportConfig` may differ.

## Versioning and overrides

`common-report-model.draft-0` and `report-prepared-data.draft-0` are experiment
markers, not compatibility promises. Before support:

1. formalize the current artifact schema in its existing task;
2. resolve compiler ownership and distribution;
3. decide whether the logical model is an authoring source or an internal build
   model;
4. define additive/minor/breaking compatibility rules; and
5. require migration fixtures for every supported prior version.

Overrides are keyed by profile ID, profile version, and stable block ID. Unknown
blocks or unsupported override properties are errors. Overrides never mutate
prepared data or source/evidence identity.

## Bounded proving implementation

`prototypes/common-report-model/prove_model.py` implements only:

- draft version and reference validation;
- named prepared measures bound to exact dataset fields;
- narrative, metric-strip, and basic table lowering;
- profile capability checks; and
- compilation to the current artifact shape.

It does not render HTML/PDF/XLSX. RPT-C03 adds bounded visualization bindings;
RPT-C04 runs the existing render pipeline on a realistic compiled fixture.

The implementation is intentionally small and disposable. A successful proof
does not authorize moving it into the production compiler.

