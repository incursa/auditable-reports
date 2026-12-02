# Reporting and Business Metrics reconciliation — 2026-12-02

> Historical qualification evidence. This packet records the observed repository,
> package, pull-request, and ClickUp state on the stated date. It is not a standing
> roadmap, a business-semantics approval, a renderer qualification, or production
> adoption authority.

## Boundary retained

- `incursa/business-metrics` owns prepared business values, their semantic identity,
  calculation evidence, units, scope, and provenance.
- `incursa/auditable-reports` owns the compiler, canonical `artifact.json`, artifact
  schema, validation, and renderer adapters.
- Data Analytics owns the renderer. This review did not build, fork, replace,
  redistribute, or reverse-engineer it.
- A report consumer may display completed prepared values, but it must not recompute
  or reinterpret them.

## Current source and package state

| Authority | Current state | Qualification consequence |
| --- | --- | --- |
| Auditable Reports | Public Apache-2.0 repository; `main` is `56ba82caf5adc51dbbcdcf7130429d7a5122c299`; no other open pull requests before this reconciliation PR | PR #11 integrated the compiler, schema, source/reference parity, portability, prepared-data, and report-scenario candidates. Current-main CI run `46323568484` and CodeQL run `46323574464` succeeded. |
| Business Metrics | Internal repository; `main` is `bb87c222b1436d15e5813c9429cb7e5a7a961591`; no open pull requests | PRs #1, #2, and #3 are merged. The repository is no longer an unmerged bootstrap candidate. |
| Business Metrics packages | Tags `v0.1.0` (`76e40cadae37b6de39ed5d67330378646ac9d603`) and `v0.1.1` (`bb87c222b1436d15e5813c9429cb7e5a7a961591`) | Protected run `46432548529` published `Incursa.BusinessMetrics` and `Incursa.BusinessMetrics.Tabular` 0.1.0; its later tag step failed, but the tag now resolves to the release merge. Protected run `46709237307` qualified, promoted, verified, and tagged the allowlisted `Incursa.BusinessMetrics.Tabular` 0.1.1 package. |
| Current adapter contract | `Incursa.BusinessMetrics.Tabular` 0.1.1 depends exactly on `Incursa.BusinessMetrics` 0.1.0 and supports `Incursa.Tabular` `[2.3.1,3.0.0)` | Publication and package qualification do not approve Business Metrics draft specifications, select a production host, or prove a renderer. |
| Auditable Reports Node tooling | Private repository tooling package metadata is version `0.1.0`; the repository has no release distribution | This is build tooling, not an authoritative Data Analytics renderer distribution. |

### Pull-request reconciliation

- Auditable Reports PR #11 is merged. The historical branch heads for PRs #2–#10
  are all ancestors of current `main`, including branches whose individual stacked
  PRs were closed without a direct merge. Reopening or replaying that stack would
  duplicate integrated work.
- Business Metrics PRs #1–#3 are merged. Earlier evidence that describes PR #1 as
  open or unpublished is superseded by the current merge, protected publication,
  and tag receipts above.
- There is no current implementation PR in either repository that needs adoption or
  rescue.

## What is already implemented

Current Auditable Reports `main` contains:

- the canonical compiler and consumer-boundary proposal;
- artifact schema v1, pinned validation, compatibility guidance, and fixtures;
- block, dataset, source, and manifest-reference parity checks;
- Windows and Linux contract CI;
- bounded prepared-data and visualization compilation proofs;
- exact-value, unsafe-input, resource-limit, cancellation, target-profile, and
  112-row grouped report scenarios;
- the RPT-C09 owner packet and renderer-distribution recommendation.

Current Business Metrics `main` contains:

- the prepared result and evidence contract;
- the owner-accepted semantic profile as an explicitly versioned draft contract;
- the bounded Tabular adapter and package-only qualification;
- the reproducible `average_order_value = 110 USD` CLI, dashboard-model, and
  canonical Auditable Reports artifact projections without renderer recomputation;
- specification validation and release controls.

These implementation facts do not themselves approve the draft specifications or
the proposed Auditable Reports decisions.

## Renderer qualification remains blocked

[RPT-C08](https://app.clickup.com/t/1k5t0e20j71) correctly remains blocked.
The installed Data Analytics 1.2.2 package does not contain the required existing
adapter entry points:

- `skills/build-report/scripts/deliver_portable_artifact.mjs`;
- `skills/build-report/scripts/build_portable_artifact.mjs`;
- `skills/build-report/scripts/extract_portable_chart_svgs.mjs`.

The separately observed React runtime does not provide an applicable distributable
license declaration or authoritative adapter source. The local materialized
Chart.js/Paged.js proof therefore remains a proof baseline, not shared-renderer
qualification. The known 390 px representation remains an owning-renderer failure;
it previously measured 792 px wide.

Exact unblock condition: provide the authoritative existing renderer source and
applicable redistribution/license authority, or a separately licensed supported
distribution. Then pin its source, runtime, assets, licenses, integrity, host
profile, and rollback receipt before running prepared-value parity, offline closure,
keyboard/reduced-motion, 390/1280 responsive, and paginated/print qualification.

## ClickUp reconciliation

### Reporting list `901422164626`

| Work | Live status | Evidence-based disposition |
| --- | --- | --- |
| RPT-C09 | Closed | Consistent with merged PR #11 and current-main CI. |
| RPT-C01–RPT-C07 | Awaiting Approval | Implementation branches are integrated into `main`. Retain approval gates for proposed decisions/specifications; do not create replacement implementation PRs. |
| RPT-C08 | Blocked | Retain until canonical renderer source, distribution rights, immutable receipt, mobile correction, and the full qualification matrix exist. |
| Canonical compiler ownership `86bcgjazx` | Awaiting Approval | ADR 0015 is proposed and present on `main`; the manual owner decision is not self-approved by this packet. |
| Artifact schema `86bcgjadc` | Awaiting Approval | Schema implementation is on `main`; owner acceptance/compatibility disposition remains distinct. |
| Reference parity `86bcgja9f` | Awaiting Approval | Implementation and tests are on `main`; reconcile the tracker after owner review rather than repeating the code. |
| File/document provenance `86bcgjakp` | Blocked | Its artifact-schema approval dependency remains visible; no provenance contract was invented here. |
| Mobile overflow `86bcgjb37` | Blocked | Owned by the unavailable canonical renderer distribution, not generated report HTML. |
| Required-CI policy `86bcgjaxd` | Blocked | Repository/security policy change remains separately authorized. |
| Smaller portability/docs tasks | Awaiting Approval | Their implementation is included in current `main`; reconcile acceptance rather than opening duplicate changes. |

### Business Metrics list `1800760000001434`

| Work | Live status | Evidence-based disposition |
| --- | --- | --- |
| README/MET-00 | Awaiting Approval | The internal repository, README, guidance, solution, CI, and release controls now exist. Owner may close after confirming the recorded authority/visibility/license disposition; no bootstrap work remains. |
| MET-01 | Awaiting Approval | Prepared semantics remain Business Metrics authority. This packet records, but does not approve or reinterpret, prior owner decisions. |
| MET-02 | Blocked | Implementation and packages now exist. Retain only the genuine specification/adoption gate; remove obsolete statements that package publication or PR merge is still pending. |
| MET-03 | Blocked | Prepared-value reuse proof is complete. Retain the separate Auditable Reports approval and RPT-C08 renderer gate; do not relabel the proof as rendered-report qualification. |
| MET-04 | Awaiting Approval | Structured draft requirements and validation evidence exist; approval and remaining evidence gaps stay explicit. |
| MET-05 | Awaiting Approval | Use this packet plus the existing owner packet to decide specification/adoption disposition; no new semantic approval is implied. |

## Verification observed

- Auditable Reports current-main CI `46323568484`: success on Windows and Linux.
- Auditable Reports current-main CodeQL `46323574464`: success.
- Local schema suite: 5/5 passed against the fresh reconciliation worktree.
- The local host has no usable Python installation, so the Python suite was not
  repeated locally; current-main CI is the exact-source evidence for it.
- Business Metrics protected publication run `46709237307`: source qualification,
  construction, installed-package qualification, protected promotion of one 0.1.1
  package, feed verification, and release tagging all succeeded.
- Business Metrics protected 0.1.0 run `46432548529`: source, construction,
  installed-package qualification, promotion of two packages, and feed verification
  succeeded. The tag step failed in that run; the current immutable `v0.1.0` tag
  resolves to the release merge.
- Local Business Metrics validation could not start because the host lacks its pinned
  .NET SDK `10.0.302` (installed SDKs were 9.0.321 and 11.0.100). The repository
  toolchain was not changed; protected exact-source CI/release evidence remains the
  qualification receipt.

## Selected lane result and exact next sequence

No new implementation was independently eligible without duplicating current
`main`, crossing business-semantics approval, or crossing renderer source/licensing
authority. This deduplicated packet is the bounded lane deliverable.

1. Review this packet as reconciliation evidence; do not reopen integrated stacked
   PRs merely because individual historical PRs were closed.
2. Have the Business Metrics owner disposition MET-00/MET-01/MET-04/MET-05 and
   clarify whether MET-02 remains blocked only on specification/adoption approval.
3. Have the Auditable Reports owner disposition ADR 0015, artifact schema v1, and
   reference parity already present on `main`.
4. Keep RPT-C08, mobile overflow, and renderer-dependent MET-03 adoption blocked
   until authoritative renderer source plus applicable rights are supplied.
5. After that supply, create one renderer-owner qualification candidate and execute
   the complete prepared-value-to-rendered-report matrix. Do not implement another
   renderer in either repository.
