# Renderer distribution recommendation

## Recommendation

Keep renderer distribution separately owned from the Auditable Reports
compiler and artifact package. For this closeout, support canonical artifact
production and validation but exclude interactive renderer distribution.

The next renderer owner should package the existing, proven adapter and its
pinned runtime as one immutable candidate. That candidate must identify its
source revision, package/runtime versions, licenses, integrity digests,
supported host profile, rollback path, and offline/remote-resource policy. It
must pass the same artifact at 390 px and 1280 px, keyboard and reduced-motion
checks, and paginated comparison before an interactive support claim is made.

## Ownership boundary

- Auditable Reports owns logical compilation, canonical artifact/schema,
  validation, and artifact evidence.
- Prepared-data producers own calculation, conversion, transformation,
  profiling, reconciliation, and exact values before artifact emission.
- The renderer distribution owner owns the adapter, browser/runtime closure,
  responsive behavior, host integration, licensing, integrity, and updates.
- PDF and native workbook distribution remain separately qualified target
  adapters. A successful HTML renderer does not establish either one.

## Why no dependency is added here

The installed Data Analytics 1.2.2 bundle does not contain the adapter entry
point referenced by the current proof, and the retained 390 px output exceeds
its viewport. Reconstructing a cache-only script or embedding a browser runtime
in the compiler would create an undocumented distribution and blur ownership.
The existing materialized paginated proof remains useful evidence, but is not
a releaseable interactive renderer.

This recommendation does not authorize a new designer, charting engine, PDF
renderer, package publication, or deployment.
