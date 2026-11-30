# Changelog

All notable changes to this library are recorded here. The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and versions follow [Semantic Versioning](https://semver.org/).

## [Unreleased]

### Changed
- The verification workflow uses Node.js 24 actions for checkout, Python setup, Terraform setup and artifact uploads.

### Planned
- English edition of AR-01 and AR-01-LR.

## [1.0.0] - 2026-11-30

First stable public edition.

### Added
- **AR-01 1.0.0**: IT dependencies for isolation readiness and recovery. Scenario, requirements, 5 diagrams, 10 ADRs, matrices, Terraform examples for Azure, AWS and Google Cloud, local lab, validation record.
- **AR-01-LR 1.0.0**: recovery with limited resources. Synthetic inventory, criticality rubric, runbook generator, restore drill, 9 ADRs, Terraform off-site copy examples for Azure, AWS and Google Cloud, validation record.
- Edition records in `releases/v1.0.0/`: validation report, edition scope, executive summary. PDF editions are attached to the GitHub Release.
- Repository governance: `GOVERNANCE.md`, `EDITORIAL_POLICY.md`, `CONTRIBUTING.md`, `SECURITY.md`, `CODE_OF_CONDUCT.md`, `CODEOWNERS`, issue and pull request templates, CI workflow, `catalog.json`, `CITATION.cff`.

### Changed
- Text files normalized to LF line endings so scripts run on Linux and in CI. Content is unchanged.

### Fixed
- `packages/AR-01/tests/run_checks.sh` no longer removes the committed `validation/local-lab-results.json` when it runs. Each run's output is still written to `validation/run-<UTC>/`.

[Unreleased]: https://github.com/vlds-git/utility-resilience-commons/compare/v1.0.0...HEAD
[1.0.0]: https://github.com/vlds-git/utility-resilience-commons/releases/tag/v1.0.0
