# ADR 0015: Keep the report compiler and artifact contract in Auditable Reports

- Status: accepted
- Date: 2026-11-29
- Authority: application of accepted portfolio ADR `ARCH-001`

## Context

The report compiler currently exists in two repositories. `auditable-reports`
contains the compiler, canonical `artifact.json` contract, validators, fixtures,
rendering adapters, and release evidence. `auditable-reports-vsce` contains an
exact, provenance-recorded copy so that the editor can compile and preview a
report without an unpublished package dependency.

Portfolio ADR `ARCH-001` requires every contract and package to have exactly
one source and release authority. A compatibility copy may not become a second
authority. The existing VS Code synchronization check already implements that
boundary; replacing it during closeout would add distribution work without
changing observable report behavior.

## Decision

`incursa/auditable-reports` is the sole source and release authority for:

- the Report Markdown compiler and its configuration contract;
- the canonical report artifact and versioned JSON Schema;
- artifact validation, reference parity, fixtures, and compatibility policy;
- report-level evidence contracts and target-adapter receipts.

`incursa/auditable-reports-vsce` is a consumer and editor-preview surface. Its
compiler files are compatibility copies pinned to an immutable Auditable
Reports commit and SHA-256 provenance. Synchronization is an explicit
maintenance operation; ordinary builds verify the pin. The extension must not
independently evolve compiler behavior or publish the copied compiler as a
separate authority.

The shared Data Analytics renderer, Chart.js/Paged.js print adapters, Tabular,
Business Metrics, and Charting Gantt retain their accepted boundaries. They do
not acquire compiler or artifact-schema ownership through this decision.

An ownership transfer requires a separately reviewed authority-transfer record,
an immutable compatibility candidate, consumer migration evidence, and a
rollback plan as required by portfolio ADR `ARCH-001`.

## Consequences

- No new compiler package is required for the closeout candidate.
- The VS Code copy remains deliberate technical duplication, not co-ownership.
- Compiler defects are fixed and released from Auditable Reports, then synced
  and provenance-verified in the extension.
- The missing authoritative interactive-renderer distribution remains a
  separate delivery dependency; this decision does not disguise it as compiler
  work.

## Verification

- Auditable Reports audit revision reviewed the VS Code implementation at
  `8293b28a1849d7b022eb02607101b05286b00ede`.
- The extension documents the pinned-copy boundary and exposes
  `npm run compiler:sync` as the explicit synchronization operation.
- Auditable Reports compiler, schema, parity, and portability checks run in the
  RPT-C09 integration candidate on both Windows and Linux.

