# Utility Resilience Commons v1.0.0

First stable public edition, November 30, 2026.

## Packages

| Package | Version | Summary |
| --- | --- | --- |
| AR-01: IT dependencies for isolation readiness and recovery | 1.0.0 | Maps IT dependencies across normal operation, preparation, isolation, recovery and reconnection: local identity, name resolution, time, certificates, backup access and recovery credentials. |
| AR-01-LR: Recovery with limited resources | 1.0.0 | Synthetic service inventory, criticality rubric and a runbook generator for staged restoration by a small team, plus a local restore drill. |

The content of both packages is in Portuguese. An English edition is planned.

## Evidence

- Static checks and local lab exercises: [validation report](https://github.com/vlds-git/utility-resilience-commons/blob/v1.0.0/releases/v1.0.0/D_Relatorio_Validacao.md).
- Terraform 1.13.5 on Windows (formatting, initialization, validation, tests with simulated providers): AR-01 passed 7 test cases per provider. AR-01-LR passed 4 (Azure), 5 (AWS) and 3 (Google Cloud).
- Not performed: authenticated cloud deployment, utility field exercise, independent OT assessment.

## Assets

| File | Content |
| --- | --- |
| `A_AR-01_v1.0.0.pdf` | AR-01 edition |
| `B_AR-01-LR_Limited_Resources_v1.0.0.pdf` | AR-01-LR edition |
| `D_Relatorio_Validacao_v1.0.0.pdf` | Validation report |
| `E_Escopo_da_Edicao_v1.0.0.pdf` | Edition scope |
| `F_Resumo_Executivo_v1.0.0.pdf` | Executive summary |
| `SHA256SUMS-assets.txt` | Checksums of the files above |

## Licenses

Code: MIT. Documentation, diagrams and matrices: CC BY 4.0. See [LICENSE.md](https://github.com/vlds-git/utility-resilience-commons/blob/v1.0.0/LICENSE.md).
