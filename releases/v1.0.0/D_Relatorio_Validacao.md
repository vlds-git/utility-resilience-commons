# Validação técnica
Primeira edição estável · v1.0.0 · 30 de novembro de 2026.

| Pacote | Azure | AWS | Google Cloud |
| --- | --- | --- | --- |
| AR-01 | 7/7 | 7/7 | 7/7 |
| AR-01-LR | 4/4 | 5/5 | 3/3 |

Os valores representam casos aprovados em terraform test com provedores simulados. As seis raízes passaram pelas verificações de formatação, inicialização, validação de configuração e testes com Terraform 1.13.5 em Windows. A tabela de execução está em packages/AR-01/validation/terraform-windows/summary.csv.

O laboratório do AR-01 cobre dependências de inicialização, ciclos e pontos únicos de falha. No AR-01-LR, os ensaios locais cobrem a classificação de serviços e a restauração de cópias, inclusive com chave ausente, cópia adulterada e ordem de recuperação incorreta.

O comportamento em conta cloud autenticada, a recuperação em uma utility e os tempos reais de restabelecimento dependem de ensaio no ambiente de destino. O registro de cada pacote identifica o escopo da avaliação por especialista OT.

## Licenças

Copyright © 2026 Victor Laranjeira dos Santos. O código autoral, incluindo Terraform, scripts e testes, é disponibilizado sob a licença MIT. A documentação autoral, os diagramas e as matrizes são disponibilizados sob Creative Commons Atribuição 4.0 Internacional (CC BY 4.0), https://creativecommons.org/licenses/by/4.0/. Ao compartilhar esses materiais, atribua o crédito ao autor e ao Utility Resilience Commons, inclua o link da licença e indique suas alterações. Materiais de terceiros mantêm seus próprios termos.
