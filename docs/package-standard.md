# Package standard

Every architecture package (`packages/AR-xx`) answers one architecture question and contains the elements below. A package can be published as *stable* only when every required element is present, or when the package explains why an element does not apply.

## Required content

| Element | Location | Content |
| --- | --- | --- |
| Overview | `README.md` | The question, intended user, status, version and entry points |
| Architecture | `docs/AR-xx_vX.Y.Z.md` | Objective, audience, synthetic scenario grounded in documented situations, assumptions, responsibility boundaries, requirements |
| Decisions | `adrs/` | One ADR per decision: context, options, decision, consequences, economic limits, alternatives |
| Diagrams | `diagrams/` | Editable source (`.dot`) plus rendered `.svg` and `.png`. At least one simplified and one technical view |
| Matrices | `matrices/` | Dependencies, risks, options and mappings to CISA/NIST (and NRECA/NARUC where verifiable) as `.csv` |
| Adaptation guidance | `docs/` | What an operator must replace, decide and test locally |
| Tests | `tests/` | Static checks and unit tests; `run_checks.sh` runs every available layer and records `SKIPPED`, never `PASS`, for layers it cannot run |
| Validation | `validation/` | Recorded results, the conditions they ran under, and what they do not show |
| References | `references/` | Sources and the limit of what each source supports |
| Review | `review/REVIEW.md` | IT and OT review status, scope, and pending items |

## Infrastructure as code (when technically reproducible)

For cloud or hybrid components that can be reproduced, provide Terraform (or an equivalent tool) examples, **separately** for Azure, AWS and Google Cloud, each with:

- `versions.tf` with a pinned Terraform version and a committed `.terraform.lock.hcl`
- `variables.tf` with validations, plus a `terraform.tfvars.example` that uses only placeholder values
- `tests/*.tftest.hcl` that run with simulated (mock) providers
- a README section on prerequisites, cost and safe teardown

IaC across three providers does not mean emulating industrial OT in the cloud, or reproducing services that have no equivalent. If a package is fully physical or on-premises, it explains which components can be automated and which cannot. Provider examples can be added progressively.

## Data rules

- All inventories, topologies and scenarios are **synthetic** and labeled as such.
- Examples use reserved documentation values (RFC 5737 addresses, `example.org`, all-zero IDs).
- `.tfvars`, state files, plans and run outputs are never committed (see `.gitignore`).

## Versioning

- Packages use Semantic Versioning: **major** for a changed recommendation or removed decision, **minor** for new decisions, providers or tests, **patch** for corrections and clarifications.
- The architecture document file name carries its version (`AR-01_v1.0.0.md`).
- A library release (`vX.Y.Z` tag) lists the package versions it contains in `catalog.json` and `CHANGELOG.md`.

## Status values

| Status | Meaning |
| --- | --- |
| `candidate` | Topic under consideration; no content committed |
| `draft` | Work in progress on a branch; not released |
| `stable` | Released, meets this standard, and has a recorded IT review |
| `deprecated` | Superseded; kept for traceability |
