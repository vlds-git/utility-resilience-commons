# Review record

This is the library-wide record of who reviewed what, and in what scope. Each package's `review/REVIEW.md` has the package-level detail. A review is not a compliance certification, a security guarantee or approval to deploy.

## Approved reviewers

| Name | Role | Scope | Approved | Status |
| --- | --- | --- | --- | --- |
| Victor Laranjeira dos Santos | Maintainer, IT reviewer | IT architecture: identity, networks, hybrid connectivity, infrastructure services, backup, observability, cloud IaC | — | Active |

No external IT or OT reviewers have been approved yet. Credits are listed only with consent.

## Reviews by release

### v1.0.0 (2026-11-30)

| Package | IT review | OT review | Pending OT scope |
| --- | --- | --- | --- |
| AR-01 1.0.0 | Author self-review completed 2026-11-30 | **Not performed.** Conceptual, not validated for OT use. | IT dependencies at the OT boundary; operational consequences of isolation and reconnection |
| AR-01-LR 1.0.0 | Author self-review completed 2026-11-30 | **Not performed.** Conceptual, not validated for OT use. | Services SVC-03, SVC-05 and SVC-13 and the disconnection decisions |

**Automated verification:** see [`releases/v1.0.0/D_Relatorio_Validacao.md`](../releases/v1.0.0/D_Relatorio_Validacao.md) and each package's `validation/` folder.

**Not covered by any review in this release:** authenticated cloud deployment, utility field exercise, independent OT assessment, external adoption.

## How to add an entry

When a review is completed, record the reviewer (with consent), date, version examined, scope, restrictions and a reference to the evidence, both here and in the package's `review/REVIEW.md`, in the same pull request.
