# Security policy

## What to report privately

- **Exposed sensitive information** in this repository or its history: anything that could identify a real organization, environment or person, or any credential, key or identifier that looks real.
- **Vulnerabilities** in the code here (Terraform examples, scripts, tools) that would make a lab deployment unsafe beyond what the documentation states.
- A design recommendation you believe would create a **dangerous condition** if followed as documented.

## How to report

Use GitHub's **private vulnerability reporting**: open the [Security tab](../../security) and choose **Report a vulnerability**. Only the maintainer can see the report.

**Do not** open a public issue, discussion or pull request that repeats the sensitive content.

Please include the file path, commit or release, and a short description. Do not include the sensitive value itself if you can point to its location instead.

## What happens next

| Step | Target |
| --- | --- |
| Acknowledgement | within 5 business days |
| Initial assessment | within 10 business days |
| Removal of exposed content (including history rewrite, if needed) | as soon as confirmed |
| Fix or documented mitigation for a code issue | depends on severity; tracked in the advisory |

These are good-faith targets for a project maintained by one person, not a service-level agreement.

## Out of scope

- **Incidents at a utility.** This project is not an incident response channel. In the United States, report incidents to [CISA](https://www.cisa.gov/report) and follow your own organization's procedures and regulatory obligations.
- Findings that apply only to the intentionally simplified lab examples and are already documented as limitations (see each package's `validation/` and `review/` folders).

## Supported versions

Only the latest release of each package receives fixes. Earlier releases stay available for traceability.
