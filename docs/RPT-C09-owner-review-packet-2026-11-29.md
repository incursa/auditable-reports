# RPT-C09 owner review packet

Prepared: 2026-11-29  
Status: review candidate; no merge, publication, deployment, or specification
approval performed

## Recommended disposition

Review one integrated Auditable Reports pull request instead of reconciling the
two divergent PR stacks. If approved, merge that candidate and close the
superseded component PRs. Keep `SPEC-001` draft and approve it separately.

Adopt the smallest useful scope now: the authoritative compiler, canonical v1
artifact schema, artifact/reference validation, exact prepared values, and
portable Windows/Linux contract checks. Treat the common logical model and
cross-target presentation profiles as proved experiments, not production API.

Adopt no new direct .NET dependency in Auditable Reports. Published
`Incursa.Tabular` and `Incursa.Tabular.Transforms` `2.3.0` are qualified with
an exact lock for an upstream `net10.0` producer and preserve the exact decimal
reference value `110`; the compiler continues to consume canonical artifact
JSON. The report compiler and renderers do not execute Tabular transforms or
business calculations.

Do not claim a supported end-to-end interactive report distribution yet. The
installed Data Analytics 1.2.2 bundle does not contain the adapter entry point
that Auditable Reports invokes, and its current 390 px representation exceeds
the viewport. Existing paginated outputs prove the bounded print pipeline, but
they do not prove a currently distributable responsive renderer.

## Exact candidate inputs

The immutable input manifest is
[`docs/evidence/rpt-c09-candidate-inputs.json`](evidence/rpt-c09-candidate-inputs.json).
It records the main base, component PR heads, VS Code consumer revision,
Business Metrics correction, independent artifact digest, and Standard
`0.1.0-rc.1` tuple. The integrated pull request and its final-head CI run are
recorded below after GitHub qualification.

The shared-foundation package inventory, hashes, closure, and runtime results
are recorded separately in
[`docs/evidence/rpt-c09-shared-foundation-adoption.json`](evidence/rpt-c09-shared-foundation-adoption.json).

| Input | Pull request | Head |
| --- | --- | --- |
| RPT-C01 compiler/ownership audit | #2 | `2af4c217f8249f865cd97c97056426f8dcbb582d` |
| RPT-C02 common model draft | #4 | `823c9b20b8ee43dcfff21a040d7dbcd129370a80` |
| RPT-C03 visualization bindings | #3 | `658e93daaf93c81c8844577f309544021970c078` |
| RPT-C04 profiles/proof | #6 | `e70f68512d32843dd44fca628d89c169d3a93f7a` |
| RPT-C05 adoption plan | #5 | `11923cee6bd792225c688c19f5b9590bf1671a30` |
| RPT-C07 compiler hardening | #7 | `771b97d566fa9f78edcbff16da78c92af3636bab` |
| Artifact parity | #8 | `4ec3322747e31cce3d9e1ff1704f674aef8bee98` |
| Versioned schema | #9 | `ed7fbed1154dca01a9618c2a5a1c6263857b1147` |
| Portable checks | #10 | `7212e11c4a88c00e17ea28e9887f24b15f2c975b` |
| Integrated closeout candidate | [#11](https://github.com/incursa/auditable-reports/pull/11) | `f30d2eb041b8da1ee1f9dbc08950ed565f63c0b6` qualification baseline |
| Business Metrics correction | [incursa/business-metrics#1](https://github.com/incursa/business-metrics/pull/1) | `9a65749a9b397cc29adc879d52f9f468e7c1ebcd` |

## Specification state

SpecAttest project `incursa-auditable-reports`, specification `SPEC-001`, has
169 requirements and remains draft. Core validation
`val_e1a6f9f78e404628aec3925350942c2f` reported zero findings against the exact
Standard `0.1.0-rc.1` tuple. Closeout evidence revisions include `AUTH7 r2`,
`AUTH8 r2`, `COMP7 r3`, `COMP8 r2`, `COMP29 r4`, `DATA15 r2`, `MODEL4 r3`,
`MODEL5 r2`, `EVID3 r2`, `PAGE17 r3`, `RESP13 r2`, and `SAFE3 r2`; RPT-C07
verification requirements are revision 3 where evidence was expanded.
Shared-foundation evidence advances `DATA9` to revision 4 and `EVID2` to
revision 3 without changing their normative statements.
Validation and tests are evidence, not normative approval. No requirement was
promoted or published.

## Supported and proved scope

| State | Capability |
| --- | --- |
| Candidate for support | Auditable Reports is the compiler, artifact, schema, validator, and evidence authority; the VS Code extension is a pinned consumer/editor preview. |
| Candidate for support | Versioned v1 artifact schema, unknown-field rejection, block/source reference parity, exact decimal preservation or fail-closed behavior, and Windows/Linux contract execution. |
| Bounded proof | A realistic 1,200-row delivery report shares prepared content across responsive and paginated profiles, with grouping, subtotals, repeated table/page content, physical pagination, and deterministic materialized output. |
| Bounded proof | RDL, Crystal, Power BI semantic models, and Vega-Lite informed a model-plus-profiles design. The proof rejects one universal geometry or interaction definition. |
| Bounded proof | Business Metrics emits the already calculated decimal value `110` plus definition, dataset, unit, scope, hash, source fingerprint, and calculation policy. Auditable Reports v1 schema independently accepts artifact SHA-256 `42eda87541f7dc34e8f5db620277d9aaf776c9506f9700fd36a6e611d98b85d8`; no renderer recomputation is present. |
| Qualified upstream option | Published `Incursa.Tabular` and `Incursa.Tabular.Transforms` `2.3.0` restore from the private feed with an exact lock and pass an independent exact-decimal transform. They are an optional producer implementation, not part of the compiler or renderer. |

The print adapters share evaluated content, identity, reading order, exact
values, provenance references, groups, and visualization intent with HTML.
Physical page breaks, repeated page furniture, fragmentation, fixed dimensions,
PDF checks, responsive overflow/interaction, embedded host behavior, and native
workbook structure remain target-specific.

## Explicit exclusions and blockers

- The common logical model, visualization grammar, and ADR 0014 remain proposed.
- No authoritative interactive-renderer adapter is present in the installed
  Data Analytics 1.2.2 distribution. Fresh end-to-end HTML delivery is blocked.
- The 390 px representation is 792 px wide; 1280 px is not a substitute for the
  missing mobile acceptance case.
- Existing paginated artifacts are qualification fixtures, not evidence of a
  current operational report or production adoption.
- Excel/native workbook, embedded-host interaction, file/document provenance,
  and ERP behavior are unsupported in this candidate.
- Business Metrics' broader Standard projection currently fails its pinned
  native-schema check; that separately owned RC1 reconciliation is not hidden by
  the passing report-artifact validation.
- The broader 22-package Tabular ecosystem is now published at `2.3.0`, but
  this work claims Auditable Reports integration only for the exact prepared-
  data producer closure exercised here: Tabular, Transforms, the transitive
  Pipelines package, and Types.Primitives `2.1.0`. Other extensions are not
  source-linked Auditable Reports dependencies merely because they exist.
- The defective `2.2.0` coordinate remains excluded. It served differing
  package contents and its extension graph was runtime-incoherent; it is not
  present in the current consumer fixture or dependency lock. Historical defect
  details remain assigned to [tabular-dotnet issue #43](https://github.com/incursa/tabular-dotnet/issues/43).
- No packages were published and no release or deployment was performed.

## Verification ledger

| Evidence | Result |
| --- | --- |
| RPT-C07 CI run `46207270492` | Success; 35 focused and 58 full Python tests recorded on component head. |
| Artifact parity CI run `46207895069` | Success. |
| Schema CI run `46208551208` | Success. |
| Portability CI run `46208907766` | Success on Windows and Ubuntu. |
| Business Metrics independent artifact validation | Pass against Auditable Reports v1 schema; exact artifact digest recorded above. |
| Tooling dependency audit | `npm audit` reports zero known vulnerabilities after pinning AJV 8.20.0 and Puppeteer Core 25.19.0; the declared Node floor is aligned to the latter at 22.12.0. |
| Integrated candidate CI run `46239273949` | Success on qualification baseline `f30d2eb041b8da1ee1f9dbc08950ed565f63c0b6`: 5 Node schema cases and 78 Python tests on both Windows and Ubuntu; PowerShell parsing, artifact/HTML validation, and Linux renderer syntax checks passed. |
| SpecAttest core validation | `val_e1a6f9f78e404628aec3925350942c2f`, 169 draft requirements, zero findings, exact Standard `0.1.0-rc.1` pin. |
| Published Tabular package-only reference | Pass from a new empty cache with `--locked-mode --no-http-cache`: exact decimal `110`, one row, zero rejections; direct pins `Incursa.Tabular [2.3.0]` and `Incursa.Tabular.Transforms [2.3.0]`; closure pins Pipelines `2.3.0` and Types.Primitives `[2.1.0]`. |
| Package and assembly identity | Pass: core and Transforms loaded and executed together at assembly version `2.3.0.0`; nupkg SHA-256 values and lock hash are recorded in the shared-foundation adoption record. |
| Tabular release provenance | PR `incursa/tabular-dotnet#42`; published source `f0fac02a60a313146f4c2d417af9ca7441892d16`; tag `v2.3.0`; protected promotion run `46310256880` succeeded. |

The adversarial closeout pass found that proof blocks could omit `sourceId` and
emit schema-invalid cards, charts, or tables. The integrated candidate now
fails those inputs before emission, revalidates every emitted data item's source
against the manifest, and includes independent negative regression cases.

## Consequential owner choice

Choose one renderer disposition:

1. **Recommended for closeout — exclude interactive distribution.** Merge the
   compiler/schema/validation candidate, keep RPT-C08 and mobile qualification
   blocked, and make no interactive support claim.
2. **Require interactive support before merge.** Authorize a separately
   versioned Incursa-owned distribution of the existing adapter/runtime, with
   exact source, version, license, integrity, rollback, 390/1280 qualification,
   and final-target evidence. This distributes an existing renderer; it does
   not authorize a new charting or report engine.

Restoring an undocumented cache-only script is not a release option. A shared
renderer owner may later supply the same immutable contract, but the closeout
must not invent a competing permanent abstraction while waiting.
The separately owned recommendation is
[`docs/renderer-distribution-recommendation-2026-11-29.md`](renderer-distribution-recommendation-2026-11-29.md).

## Merge and release proposal

After reviewer approval, merge the integrated candidate to `main` and close
PRs #2-#10 as superseded or merged-by-integration. Merge the Business Metrics
correction only through its existing PR after its independently owned Standard
projection is reconciled or explicitly waived by that owner. Do not publish an
Auditable Reports package: the Node package is private tooling, and this work
does not establish a releaseable interactive renderer. Keep ADR 0014 and all
169 requirements draft until their explicit review gates are met.
