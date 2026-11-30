# Editorial and content policy

This repository is public. Anything merged here can be copied, indexed and archived permanently. These rules apply to every issue, discussion, pull request, comment and attachment, including the maintainer's own work.

## Never submit

Do not include any of the following, even partially, in redacted form or "for context":

- the name of a utility, its staff, vendors or customers, or anything that lets a reader infer them
- real network topologies, IP addresses, hostnames, domain names, VLAN or zone names, or site locations
- credentials, keys, tokens, certificates, connection strings, account, subscription, tenant or project IDs
- real asset inventories, configuration exports, logs, screenshots or diagrams of a real environment
- details of a real incident that is not already public, including dates, durations and affected systems
- switching orders, protection logic, control-system configuration, or anything that would help someone operate or disrupt equipment
- information you are not authorized to share because of an employer, a client, a contract or a law

A combination of individually harmless details can still identify an environment. If in doubt, leave it out or ask the maintainer privately first.

## How to describe a real situation

Scenarios may come from real experience, but must be **generalized and synthetic**:

- Describe the *pattern* ("the backup console authenticates against the same directory it must restore"), not the environment.
- Replace sizes, counts and timelines with ranges or illustrative values, and say they are illustrative.
- Use reserved documentation values in examples: `192.0.2.0/24`, `198.51.100.0/24`, `203.0.113.0/24`, `example.org`, all-zero account IDs and GUIDs.
- Never submit internal files as proof. The project does not require it.

Text anonymization does not remove all risk. Submissions that cannot meet this policy are declined or redirected to an appropriate private channel.

## Claims and evidence

- State what was tested, under which conditions, and what was not.
- Do not claim that a design prevents outages, incidents, data loss or accidents.
- Recovery-time or operational-benefit claims need measurements from the relevant environment.
- Quantitative claims and specific incidents need a direct, citable source.
- Citing CISA, DOE, NIST or any other organization is context, not endorsement.

## If something sensitive is published by mistake

Do **not** open a public issue that repeats it. Report it privately as described in [SECURITY.md](SECURITY.md). The maintainer will remove it, rewrite history where needed, and ask the affected party to rotate any exposed credential. Removing it from Git does not remove copies that others have already made.

## Moderation

The maintainer may edit, hide, lock or delete content that breaks this policy or the [code of conduct](CODE_OF_CONDUCT.md), and may restrict participation. Moderation decisions can be appealed privately.
