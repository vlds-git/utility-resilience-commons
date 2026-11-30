# Contributing

Thank you for helping make IT resilience guidance more useful to small utilities. Contributions are welcome in four forms. Each has a different path.

| You want to… | Use | Who can do it |
| --- | --- | --- |
| Describe a recurring problem or scenario (generalized) | [Scenario proposal](../../issues/new?template=scenario-proposal.yml) issue | Anyone |
| Report an error, a broken test or an unclear decision | [Correction](../../issues/new?template=correction.yml) issue | Anyone |
| Suggest a new architecture topic | [Topic proposal](../../issues/new?template=topic-proposal.yml) issue | Anyone |
| Become a reviewer | Private application ([GOVERNANCE.md](GOVERNANCE.md#reviewer-application-and-approval)) | Qualified professionals |
| Report exposed sensitive data or a vulnerability | Private report ([SECURITY.md](SECURITY.md)) | Anyone |

**Before you write anything, read the [editorial policy](EDITORIAL_POLICY.md).** This repository is public: never include names, addresses, topologies, credentials or incident details from a real environment.

## Pull requests

Changes to the published architectures are made by the maintainer or approved reviewers. If you are not one of them:

1. Open an issue first, so scope and fit can be agreed before you spend time on it.
2. If the maintainer invites a pull request, fork the repository and work in a branch.
3. Complete the pull request template, including the sanitization checklist.
4. Keep ADRs, tests and limitations consistent: if you change a decision, update the test and the stated limits in the same pull request.
5. Run the package checks locally (`bash packages/<ID>/tests/run_checks.sh`). CI runs them again.

A pull request is merged only after code-owner approval, and only by the maintainer. Approval of a pull request is not certification of the content.

## Adapting a package for your own environment

You do not need permission to adapt the materials under their licenses (MIT for code, CC BY 4.0 for documentation). Work in **your own private copy**. Replace the synthetic assumptions with your authorized inventory, review criticality and dependencies with your IT and OT owners, and test with disposable data and equipment first. **Do not push your real inventory back here.**

If you are willing to document an adaptation (package version, what you changed, what you actually observed), open a correction or scenario issue with generalized content, or contact the maintainer privately.

## Style

- One decision per ADR. State context, options, the decision, consequences and limits.
- Diagrams: commit the editable source (`.dot`) together with the rendered `.svg`/`.png`.
- Tables: `.csv` with a header row and UTF-8 encoding.
- Line endings: LF (enforced by `.gitattributes`). Windows PowerShell scripts keep CRLF.
- Versioning: [Semantic Versioning](https://semver.org/) per package and per library release.

## Credit

Contributors and reviewers are credited in the release notes and the review record, only with their consent and in proportion to their documented participation.
