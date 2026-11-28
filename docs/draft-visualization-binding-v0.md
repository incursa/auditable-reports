# Draft prepared visualization binding v0

Status: experimental; RPT-C03 bounded proof  
Depends on: `docs/draft-report-model-v0.md`

## Decision

Use Vega-Lite as a design influence, not as the Auditable Reports artifact or a
new required runtime. The bounded model shares named prepared datasets,
semantic field types, a mark family, x/y encodings, a single prepared series,
zero-based scale intent, formatting/unit metadata, accessible text, and a table
alternative. It prohibits renderer-side transforms.

The proof lowers losslessly into the existing artifact's bar, line, and scatter
chart objects. A histogram lowers to an existing bar chart over an explicitly
prepared bin dataset. Existing render paths remain authoritative:

- the shared Data Analytics renderer owns interactive HTML;
- the VS Code extension owns only its editing preview;
- pinned Chart.js materializes supported print charts; and
- the exact-value semantic table remains beside each chart.

No Vega/Vega-Lite dependency, chart engine, SVG generator, or PDF path is added.

## Why not embed full Vega-Lite

Vega-Lite supports transforms including calculate, aggregate, bin, density,
lookup, pivot, regression, stack, and window operations. It also supports
selection parameters and multi-view composition. Those are valuable for
analysis, but they would create:

- a second calculation engine with JavaScript numeric and null semantics;
- measure drift between HTML, PDF, Excel, and embedded hosts;
- a much larger validation and security surface;
- interaction state that cannot be represented in static outputs; and
- pressure to reproduce the whole Vega compiler in non-web targets.

Prepared-data producers may use any reviewed tool to create aggregates, bins,
regressions, or derived fields. Auditable Reports consumes their saved results.

## Draft binding

```json
{
  "id": "variance_distribution",
  "kind": "visualization",
  "visualizationVersion": "prepared-visualization.draft-0",
  "visualKind": "histogram",
  "title": "Variance distribution",
  "textAlternative": "The highest count is in the $25–50k prepared bin.",
  "dataset": "variance_bins",
  "sourceId": "delivery_snapshot",
  "nullPolicy": "error",
  "encoding": {
    "x": {
      "field": "bin_label",
      "type": "nominal",
      "label": "Prepared variance bin"
    },
    "y": {
      "field": "workstream_count",
      "type": "quantitative",
      "label": "Workstreams",
      "format": "number"
    }
  },
  "series": [
    {
      "id": "workstream_count",
      "label": "Workstreams",
      "valueField": "workstream_count"
    }
  ],
  "scales": { "y": { "zero": true } },
  "tableAlternative": {
    "dataset": "variance_bins",
    "fields": ["bin_label", "workstream_count"]
  }
}
```

## Supported visual kinds

| Logical kind | Required prepared fields | Existing artifact lowering | Notes |
| --- | --- | --- | --- |
| `bar` | nominal x, quantitative y | `bar` | Comparison; prepared row order is display order |
| `line` | nominal x, quantitative y | `line` | Trend; x labels must already be unique and ordered |
| `scatter` | quantitative x and y | `scatter` | Relationship; row identity may remain in table alternative |
| `histogram` | prepared nominal bin label x, quantitative count/frequency y | `bar` with `intent: distribution` | Bin start/end/count belong in prepared data; no implicit binning |

The existing report table kind remains the exact-value tabular visualization.
RPT-C03 does not add pie because it is already supported in the current artifact
but is not needed to prove field/series/scale separation. A later bounded
decision can retain it for compatibility.

## Exactness and null handling

- The y field is numeric for every row.
- Scatter x is numeric for every row.
- `nullPolicy` is `error` in the proof. No target may silently coerce null to
  zero or omit it independently.
- Prepared row order is preserved. A visualization contains no renderer sort.
- Display conversion uses the declared format. The exact numeric value remains
  in the artifact dataset and semantic table.
- A histogram's bins are explicit rows with stable boundaries and labels.
- Scale hints are accepted only when the current artifact behavior is lossless;
  the proof accepts only `zero: true`.

## Series boundary

The draft has a series array so the model does not confuse a value field with a
renderer's dataset object. The bounded lowering accepts exactly one series,
matching the current artifact. Multiple series, dual axes, stacking, and shared
legends require a separate compatibility decision because they affect:

- exact table alternatives;
- color/shape accessibility;
- Chart.js and VS Code preview parity;
- Excel-native chart feasibility; and
- print density and legend placement.

Rejecting multiple series is preferred to flattening or silently dropping one.

## Static SVG evaluation

A standalone SVG adapter could provide resolution-independent print and
embedded output, but it is not necessary to prove the model boundary:

- current print output already materializes charts through pinned Chart.js;
- current artifacts retain a semantic exact-value table;
- adding an SVG generator would require typography, axes, ticks, legends,
  clipping, accessibility, sanitization, and parity tests; and
- Vega-Lite-to-SVG would add Vega runtime/compiler dependencies and versioned
  transform semantics even when transforms are prohibited.

Recommendation: defer SVG until a real vector-output or host-integration need
cannot be met by the existing static print adapter. If adopted, treat SVG as a
target adapter output generated from this bounded binding, never as canonical
report content.

## Target behavior

| Target | Preferred rendering | Fallback |
| --- | --- | --- |
| Responsive HTML | Shared renderer's interactive chart | Semantic table plus text alternative |
| Paginated HTML/PDF | Existing pinned Chart.js materialization | Semantic table plus text alternative; explicit error if chart materialization is required |
| Excel | Typed source table; native chart only after a separate bounded adapter | Table plus text alternative |
| Embedded app | Existing web renderer or host-native adapter | Table plus text alternative or declared host action |

The table alternative is not optional. A renderer may show both chart and table,
or expose the table through an accessible/detail affordance, but it cannot leave
the chart as the only carrier of values.

## Verification

The proof tests:

- responsive and paginated compilations preserve deep-equal chart definitions
  and prepared datasets;
- histograms use saved bins and lower to the current bar adapter;
- scatter fields are numeric;
- nulls are rejected;
- table alternatives use the same dataset and x/y fields;
- renderer-side transforms are rejected; and
- unsupported profile capabilities fail before rendering.

RPT-C04 adds actual shared-renderer and Paged.js/PDF evidence using a larger
synthetic report. Production adoption remains blocked on owner review and the
existing artifact schema/compiler ownership tasks.
