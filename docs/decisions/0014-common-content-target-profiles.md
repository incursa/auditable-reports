# ADR 0014: Share evaluated report content and keep target presentation profiles distinct

- Status: proposed
- Date: 2026-11-28

## Context

Auditable Reports already has a canonical artifact, a constrained authoring
format, an interactive delivery boundary, and a separate Chart.js/Paged.js
print pipeline. The VS Code extension, Charting Gantt, and Tabular have related
but different responsibilities. RPT-C01 through RPT-C04 tested whether a
semantic/prepared-data layer and common logical report definition could improve
reuse without replacing those owners.

The proof showed that narrative, prepared values, stable identities, sources,
group membership, reading order, and bounded visualization bindings can be
shared. It also showed that responsive table interaction and physical page
fragmentation are observably different: the interactive reader paginates rows
inside the UI, while PDF requires every evaluated row and explicit physical
headers before pagination.

## Proposed decision

Keep the current Auditable Reports artifact as the only canonical report
intermediate.

Permit an experimental logical definition and prepared-data package to compile
to that artifact when all requested capabilities are supported. The logical
definition may express content identity, reading order, prepared measure and
dataset bindings, explicit groups, bounded visualization intent, source
references, and accessibility alternatives. Renderers must not perform
business aggregation, filtering, binning, null coercion, or measure evaluation.

Use distinct presentation profiles for:

- responsive HTML and embedded continuous-flow behavior;
- paginated HTML/PDF geometry and physical fragmentation; and
- spreadsheet workbook structure and native spreadsheet behavior.

Profile lowering may add target-specific structures such as repeated physical
table headers, page breaks, scroll containers, workbook outlines, or host
interaction metadata. It must preserve prepared values, content identity,
source identity, and reading order, and it must record the adapter in evidence.

Do not adopt a general-purpose report designer, charting engine, PDF renderer,
RDL compatibility layer, Crystal compatibility layer, or full Vega-Lite runtime
without a separately reviewed production requirement and failed bounded proof.

## Consequences

- Existing `.report.md` and direct-artifact inputs remain supported.
- Artifact schema and compiler ownership continue under their existing ClickUp
  tasks; this ADR does not resolve them.
- The VS Code extension consumes the authoritative compiler after ownership is
  decided and remains a preview/editor surface.
- Tabular may supply typed prepared rows and Excel publication primitives but
  does not own report semantics.
- Charting Gantt keeps specialized schedule and timeline behavior until a
  second compatible consumer justifies extraction.
- Unsupported capabilities fail explicitly instead of degrading silently.
- The experimental proof is not published as a package and creates no public
  compatibility promise.

## Acceptance criteria

Change this ADR to accepted only after the compiler-owner and versioned-schema
tasks are resolved, one real report passes cross-target reconciliation, the
390 px renderer regression is dispositioned, and artifact/evidence owners
approve the adapter receipts and rollback plan.
