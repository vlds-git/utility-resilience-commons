# Repository settings (maintainer checklist)

These settings live in GitHub, not in files. Apply them **before** making the first release public. Paths refer to the repository's **Settings** page.

## General
- [ ] Description: "Open IT reference architectures for isolation readiness and recovery at small U.S. electric utilities."
- [ ] Topics: `reference-architecture`, `electric-utilities`, `cyber-resilience`, `disaster-recovery`, `terraform`, `azure`, `aws`, `google-cloud`
- [ ] Features: **Issues** on, **Discussions** on, **Wiki** off, **Projects** optional, **Sponsorships** off
- [ ] Pull requests: allow **squash merging** only; enable "Automatically delete head branches"

## Rules → Rulesets → New branch ruleset (`main`)
- [ ] Target: default branch. Enforcement: **Active**
- [ ] Bypass list: none (or only yourself, for emergencies)
- [ ] Restrict deletions
- [ ] Block force pushes
- [ ] Require linear history
- [ ] Require a pull request before merging: 1 approval, **require review from Code Owners**, dismiss stale approvals on new commits, require conversation resolution
- [ ] Require status checks to pass: `content-guard`, `offline-checks (AR-01)`, `offline-checks (AR-01-LR)` and the six `terraform (packages/…/iac/…)` jobs. They appear in the picker after the workflow has run once

As the only maintainer, you cannot approve your own pull request. Until a second reviewer is approved, either add yourself to the bypass list for pull request reviews, or set the required approvals to 0 and keep the other rules. Raise the requirement when the first reviewer joins.

## Rules → Rulesets → New tag ruleset (`v*`)
- [ ] Restrict creations, updates and deletions to the maintainer (bypass list: you)

## Collaborators and teams
- [ ] Keep collaborators to approved reviewers only, with **Triage** or **Write** (never Admin)
- [ ] When reviewers join, consider moving the repository to a GitHub **organization** (for example `utility-resilience-commons`). Organizations allow teams such as `@…/it-reviewers` and `@…/ot-reviewers` in `CODEOWNERS`, and transferring a repository keeps redirects from the old URL

## Code security (Settings → Code security)
- [ ] **Private vulnerability reporting**: enable (required by `SECURITY.md`)
- [ ] **Secret scanning** and **Push protection**: enable (free for public repositories)
- [ ] **Dependabot alerts** and **Dependabot security updates**: enable
- [ ] **CodeQL default setup**: optional (Python only)

## Actions (Settings → Actions → General)
- [ ] Allow actions created by GitHub and verified creators only
- [ ] Workflow permissions: **Read repository contents** (default token is read-only)
- [ ] Require approval for workflows from first-time contributors on forks

## Discussions categories (after enabling Discussions)
- [ ] `Announcements` (maintainer-only posts)
- [ ] `Scenario discussions` (generalized scenarios; pin a post linking `EDITORIAL_POLICY.md`)
- [ ] `Q&A`
- [ ] `Ideas`

## Labels
`scenario`, `correction`, `topic`, `needs-triage`, `needs-ot-review`, `declined`, `editorial-policy`, `AR-01`, `AR-01-LR`
