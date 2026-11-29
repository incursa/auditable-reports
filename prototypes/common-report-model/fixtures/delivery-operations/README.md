# Delivery operations rendering proof

This deterministic synthetic fixture proves that one prepared-data package and
one logical content definition can drive the current responsive and paginated
Auditable Reports paths while retaining distinct presentation profiles.

The fixture contains:

- 112 project rows in four explicit logical groups;
- five portfolio measures and five prepared subtotal measures per group;
- a prepared regional variance visualization with exact table alternative;
- growing 28-row tables with eight columns;
- paginated running content, repeated table headers, page numbers, and overflow
  checks supplied by the current print pipeline; and
- a responsive edition supplied by the current shared renderer.

All values are synthetic and deterministic. Regenerate the JSON fixture:

```powershell
python generate_fixture.py
```

Compile both profiles from the repository root:

```powershell
python prototypes/common-report-model/prove_model.py `
  --definition prototypes/common-report-model/fixtures/delivery-operations/definition.json `
  --prepared-data prototypes/common-report-model/fixtures/delivery-operations/prepared-data.json `
  --profile responsive `
  --output .work/delivery-operations/responsive/artifact.json

python prototypes/common-report-model/prove_model.py `
  --definition prototypes/common-report-model/fixtures/delivery-operations/definition.json `
  --prepared-data prototypes/common-report-model/fixtures/delivery-operations/prepared-data.json `
  --profile paginated `
  --output .work/delivery-operations/paginated/artifact.json
```

Render the responsive artifact with `render_report.py`. Feed the paginated
artifact through the existing interactive render, print extraction, Chart.js,
Paged.js, and PDF stages. Use `check_report.py` for the final validation.

If the currently installed Data Analytics plugin no longer contains the
portable delivery script expected by `render_report.py`, the bounded proof may
use `materialize_portable_baseline.mjs`. It rebinds the artifact to the portable
reader runtime already committed in the project-health baseline, launches that
runtime in a blocked-network browser, and saves the materialized report DOM. It
does not contain report layout logic and is not a production fallback. Record
this qualification limit in verification evidence.

For the paginated proof, pass `--expand-tables`. The current interactive reader
uses UI pagination and only exposes the active table page to browser printing.
The option performs bounded target lowering: it emits every prepared row in
small physical table fragments with explicit repeated headers. It does not
calculate, group, filter, or aggregate data.

```powershell
$edge = 'C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe'
node prototypes/common-report-model/materialize_portable_baseline.mjs `
  --baseline skill/create-auditable-reports/assets/examples/project-health/report.html `
  --artifact .work/delivery-operations/paginated/artifact.json `
  --output .work/delivery-operations/paginated/report.html `
  --browser $edge `
  --expand-tables
```

After producing responsive and paginated outputs, record viewport, row, page,
and repeated-header evidence:

```powershell
node prototypes/common-report-model/verify_delivery_outputs.mjs `
  --browser $edge `
  --responsive .work/delivery-operations/responsive/report.html `
  --paged .work/delivery-operations/paginated/report_paged.html `
  --artifact .work/delivery-operations/paginated/artifact.json
```

The proof does not make `grouped-table` a supported canonical artifact feature.
The experimental compiler expands each explicit group into existing narrative,
metric-strip, and table blocks. The current artifact remains canonical after
lowering.
