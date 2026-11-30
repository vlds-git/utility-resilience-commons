# Governance

This document defines who can change the Utility Resilience Commons library, how changes are reviewed, and how the scope of each review is recorded.

## Principles

1. **Architectures are curated, not crowd-edited.** Anyone can propose. Only authorized people can change published material.
2. **Each reviewer works only within declared competence.** IT review and OT review are separate, and each is recorded separately.
3. **Evidence is stated with its scope.** A test result, review or adaptation is recorded with what was examined, under which conditions and by whom.
4. **Nothing identifying or restricted is published.** The [editorial policy](EDITORIAL_POLICY.md) applies to every contribution, including the maintainer's own.
5. **No implied endorsement.** Citing an agency, standard or organization does not mean it endorses the project.

## Roles

| Role | Who | Can do | Cannot do |
| --- | --- | --- | --- |
| **Maintainer (administrator)** | Victor Laranjeira dos Santos ([@vlds-git](https://github.com/vlds-git)) | Merge to `main`, create releases, approve or revoke reviewers, moderate discussions, perform IT review | Validate OT safety, control or operational consequences |
| **IT reviewer** | Approved by the maintainer, with a recorded scope (for example identity, networking, backup or a specific cloud) | Review and approve pull requests within that scope; required reviewer through `CODEOWNERS` for the paths in scope | Merge outside scope; approve OT content |
| **OT reviewer** | A qualified, authorized OT professional, approved by the maintainer | Assess consequences for control systems, operational safety and IT/OT interfaces; record the OT review scope of a package | Approve IT-only content on behalf of IT reviewers |
| **Contributor** | Anyone who accepts the code of conduct | Open issues and discussions, propose scenarios, submit pull requests from a fork | Merge, release or change governance |

The current list of approved reviewers and their scopes is kept in [`docs/review-record.md`](docs/review-record.md). Credits are published only with the person's consent.

## Reviewer application and approval

No one becomes a reviewer automatically.

1. **Apply privately.** Send a short professional summary, a LinkedIn profile, relevant certifications (if any) and applicable projects or experience to the contact address listed on the maintainer's GitHub profile. **Do not apply through a public issue.** Applications contain personal data.
2. **Evaluation.** The maintainer checks consistency of identity, experience, area of practice, qualifications and possible conflicts of interest, and fit with the topic. Clarification is requested only when needed.
3. **Decision.** Approve, approve with a limited scope, or decline. The decision, scope and date are recorded and can be revised or revoked.
4. **Access.** Approved reviewers get repository access with the least privilege their role needs (normally *Triage* or *Write* without bypass), and are added to `CODEOWNERS` for the paths in their scope.

Personal data sent for evaluation is used only for that purpose, kept with restricted access, and retained only as long as needed. Public credit requires explicit consent.

## How a change becomes a release

```
Issue / discussion ──► triage ──► pull request ──► review(s) ──► merge to main ──► release tag
   (anyone)          (maintainer)  (author or       (CODEOWNERS:    (maintainer)     (maintainer)
                                   maintainer)      IT; OT when
                                                     applicable)
```

1. **Triage.** The maintainer screens the proposal against the editorial policy, assesses relevance, and labels it (`scenario`, `correction`, `topic`, `needs-ot-review`, `declined`).
2. **Authoring.** Changes are made in a branch and opened as a pull request with the PR template's checklist completed.
3. **Review.** While the maintainer is the sole code owner, every pull request to `main` must pass all nine required checks and resolve all review conversations. Independent approval is optional during this period. When the first additional reviewer is approved and added to `CODEOWNERS` with write access for their assigned paths, the maintainer will enable both one required approval and required code-owner review. Changes that touch control systems, operational safety or IT/OT interfaces are labeled `needs-ot-review` and cannot be released as OT-validated until an OT reviewer has recorded a review.
4. **Merge.** Only the maintainer merges. History stays linear and force-pushes to `main` are blocked.
5. **Release.** The maintainer updates `CHANGELOG.md`, the package version, `catalog.json`, the review record and `SHA256SUMS.txt`, then tags the release. See [`docs/release-process.md`](docs/release-process.md).

## Review scope record

Each package's `review/REVIEW.md` and the library-wide [`docs/review-record.md`](docs/review-record.md) state, for each release:

- what was reviewed (files, decisions, tests)
- review type: IT or OT
- the reviewer and scope (or "author self-review")
- what was **not** reviewed

A review is not a compliance certification, a security guarantee or approval to deploy.

## IT/OT boundary

The maintainer reviews IT architecture: identity, networks, hybrid connectivity, infrastructure services, backup, observability, security and digital dependencies. Anything about control systems, operational impact, worker safety or physical constraints needs a qualified OT reviewer. Until that review exists, a package is labeled **conceptual — not validated for OT use**.

Each utility keeps full authority over isolation, reconnection and changes to live equipment. Nothing in this repository authorizes or instructs such actions.

## Conflicts of interest

Reviewers declare any commercial or employment relationship that bears on a change they review, and step aside when the conflict is material. Service providers may adapt the materials for paid engagements under the license terms. That does not grant them reviewer status.

## Changes to governance

Changes to this file, `EDITORIAL_POLICY.md`, `CONTRIBUTING.md`, `SECURITY.md`, `CODEOWNERS` or the workflows are made by pull request, approved by the maintainer, and recorded in `CHANGELOG.md`.
