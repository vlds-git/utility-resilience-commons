# Utility Resilience Commons

**Open IT reference architectures to help small U.S. electric utilities prepare to isolate networks and recover the IT services their staff depend on.**

[![verify](https://github.com/vlds-git/utility-resilience-commons/actions/workflows/verify.yml/badge.svg)](https://github.com/vlds-git/utility-resilience-commons/actions/workflows/verify.yml)
![release](https://img.shields.io/badge/release-v1.0.0-blue)
![code license](https://img.shields.io/badge/code-MIT-green)
![docs license](https://img.shields.io/badge/docs-CC%20BY%204.0-green)

> **Status:** first stable edition (v1.0.0, November 30, 2026). The examples use synthetic data. None of them is a production-ready deployment, and none has been validated for operational technology (OT) use. See [Evidence and limits](#evidence-and-limits).

---

## Why this exists

Imagine a utility that has to disconnect its corporate network during an incident. Its backups may be intact. But to sign in to the backup console, the team may need the corporate directory, and that directory is one of the systems waiting to be restored. A diagram that shows only the backup server and the directory misses the credential, name resolution and recovery sequence the team needs to break that cycle.

The Commons documents these dependencies *before* a utility has to face that decision. It turns established resilience guidance into reusable decisions about networks, identity, storage and the recovery of enabling IT services, written so another team can examine, test and adapt them to its own equipment, staff and operating constraints.

## Who it is for

- IT teams at electric cooperatives, municipal utilities and small investor-owned utilities
- Managed service providers and integrators who support several utilities
- Infrastructure architects and security practitioners

## Architecture library

| ID | Title | Question it answers | Status | Version |
| --- | --- | --- | --- | --- |
| [AR-01](packages/AR-01/README.md) | IT dependencies for isolation readiness and recovery | Which identity, name-resolution, time, certificate, storage and backup dependencies must be resolved so a local core of IT services can start and be recovered without the corporate network? | Stable | 1.0.0 |
| [AR-01-LR](packages/AR-01-LR/README.md) | Recovery with limited resources | How can a small team restore essential services in stages, using a criticality rubric and a generated runbook? | Stable | 1.0.0 |
| AR-02 | Boundary, segmentation and remote access | How can teams compare connectivity options, trust zones, separation points and third-party access? | Candidate topic | — |
| AR-03 | Recovery of enabling IT services | How should teams order dependencies, recovery objectives, backup sources and exercises before reconnecting? | Candidate topic | — |

Candidate topics are not commitments. New packages depend on recurring needs, available qualified reviewers and the resources needed to maintain them (see [roadmap](docs/roadmap.md)). [`catalog.json`](catalog.json) has a machine-readable version of this table.

> **Language note:** the v1.0.0 content of AR-01 and AR-01-LR is written in Portuguese. An English edition is planned as the next release. This page and the governance documents are in English.

## What each package contains

Every package follows the [package standard](docs/package-standard.md):

```
packages/AR-xx/
├── README.md        overview, intended user, entry points
├── docs/            the architecture: scenario, assumptions, requirements, limits
├── adrs/            architecture decision records with alternatives and trade-offs
├── diagrams/        editable sources (.dot) plus rendered .svg/.png
├── matrices/        dependency, risk and mapping tables (.csv)
├── iac/             Terraform examples for Azure, AWS and Google Cloud, with tests
├── lab/             local exercises that run without a cloud account
├── tests/           static checks and unit tests; run_checks.sh runs everything
├── validation/      recorded results and their scope
├── references/      sources and the limits of what each source supports
└── review/          review record: what was examined, by whom, and its scope
```

## Getting started

```bash
git clone https://github.com/vlds-git/utility-resilience-commons.git
cd utility-resilience-commons

# Offline checks (Python ≥ 3.12, OpenSSL). Terraform 1.13.5 is optional.
python3 -m pip install -r packages/AR-01/tests/requirements.txt
bash packages/AR-01/tests/run_checks.sh
bash packages/AR-01-LR/tests/run_checks.sh
```

Windows users can run `tools/windows/run_terraform_checks.ps1`. The cloud examples are for **disposable lab subscriptions or projects only**. Read each package's `iac/README.md` for prerequisites, costs and teardown.

## Evidence and limits

What has been verified for v1.0.0:

- Static checks and local lab exercises for both packages ([validation report](releases/v1.0.0/D_Relatorio_Validacao.md)).
- Six Terraform configurations (Azure, AWS and Google Cloud for each package), run on Windows with Terraform 1.13.5: formatting, initialization, validation and tests with simulated providers. AR-01 passed 7 test cases per provider. AR-01-LR passed 4 (Azure), 5 (AWS) and 3 (Google Cloud).

What has **not** been done: an authenticated cloud deployment, a utility field exercise, an independent OT assessment, or documented external adoption. Operators must set their own service priorities, recovery targets, permissions and acceptance tests.

**IT/OT boundary.** These packages cover IT architecture. Consequences for control systems and operational safety must be assessed by qualified OT professionals. Each utility keeps full authority over isolation, reconnection and any change to live equipment. See [GOVERNANCE.md](GOVERNANCE.md#itot-boundary).

## Contributing

Anyone can propose a scenario, report an error or suggest a topic. Only authorized maintainers and approved reviewers can change the published architectures. Read these first:

- [CONTRIBUTING.md](CONTRIBUTING.md): how a proposal becomes a release
- [EDITORIAL_POLICY.md](EDITORIAL_POLICY.md): what must never be submitted (real topologies, addresses, names, secrets, incident details)
- [GOVERNANCE.md](GOVERNANCE.md): roles, reviewer approval and review scope
- [SECURITY.md](SECURITY.md): report exposed sensitive information or a vulnerability **privately**
- [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md)

## Releases and integrity

Each release is an annotated Git tag (`vX.Y.Z`) with a [GitHub Release](https://github.com/vlds-git/utility-resilience-commons/releases) that carries the PDF editions as assets. [`SHA256SUMS.txt`](SHA256SUMS.txt) covers every file in the repository tree. Each release also publishes a checksum file for its assets. Changes are recorded in [CHANGELOG.md](CHANGELOG.md), and per-edition records are in [`releases/`](releases/).

## License and citation

Copyright © 2026 Victor Laranjeira dos Santos.

- **Code** (Terraform, scripts, tests, tools): [MIT](LICENSE-MIT)
- **Documentation, diagrams and matrices**: [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)

Attribute the author and Utility Resilience Commons, link the license, and indicate your changes. Third-party materials keep their own terms. [LICENSE.md](LICENSE.md#how-to-give-credit) has the details and ready-to-use attribution examples. To cite this work, use [CITATION.cff](CITATION.cff) (GitHub shows a "Cite this repository" button).

References to U.S. agencies, standards bodies or programs provide context only. They do not imply endorsement of this project.
