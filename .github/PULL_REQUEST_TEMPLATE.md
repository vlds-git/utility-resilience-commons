## What and why

<!-- One or two sentences. Link the issue: "Closes #123". -->

## Package(s) and version impact

- [ ] AR-01 · [ ] AR-01-LR · [ ] Library / governance
- Version change: [ ] major · [ ] minor · [ ] patch · [ ] none

## Sanitization (required — see EDITORIAL_POLICY.md)

- [ ] No names of utilities, people, vendors, customers or locations
- [ ] No real IP addresses, hostnames, domains, topologies, account/subscription/tenant/project IDs
- [ ] No credentials, keys, tokens or certificates (examples use documented placeholders)
- [ ] No real inventories, logs, screenshots or configuration exports
- [ ] No non-public incident details, switching orders or control-system information
- [ ] I am authorized to contribute this material under MIT / CC BY 4.0

## Consistency

- [ ] ADRs, tests and stated limitations updated together
- [ ] Diagram sources (`.dot`) and renders (`.svg`/`.png`) updated together
- [ ] `bash packages/<ID>/tests/run_checks.sh` passes locally (or CI explains the skips)
- [ ] `review/REVIEW.md` updated if review status or scope changed

## IT/OT boundary

- [ ] This change does **not** touch control systems, operational safety or IT/OT interfaces
- [ ] This change **does**, and is labeled `needs-ot-review`
