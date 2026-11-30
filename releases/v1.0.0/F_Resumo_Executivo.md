# Resumo executivo
Utility Resilience Commons · Primeira edição estável · v1.0.0 · 30 de novembro de 2026.

Uma pequena distribuidora que precise isolar a rede corporativa pode perder acesso ao diretório que autentica a equipe, ao DNS que localiza os servidores ou ao catálogo que abre as cópias de segurança. A arquitetura AR-01 descreve como identificar essas dependências e preparar a recuperação dos serviços de TI em uma ordem verificável.

O AR-01 apresenta um núcleo local, credenciais de emergência, resolução de nomes e cópias recuperáveis. Seus diagramas e matrizes permitem identificar dependências circulares. Laboratórios separados em Azure, AWS e Google Cloud ilustram controles de rede, identidade e armazenamento.

O AR-01-LR orienta equipes pequenas a selecionar os serviços essenciais, classificar dependências e gerar um roteiro de recuperação a partir do inventário. O exercício local permite verificar a integridade da cópia e a sequência de restauração.

Os resultados documentados abrangem testes locais, análise estática e Terraform com provedores simulados. O desempenho em campo, os tempos de restauração e as decisões na fronteira TI/OT requerem dados, responsáveis e evidência do ambiente de aplicação.

## Licenças

Copyright © 2026 Victor Laranjeira dos Santos. O código autoral, incluindo Terraform, scripts e testes, é disponibilizado sob a licença MIT. A documentação autoral, os diagramas e as matrizes são disponibilizados sob Creative Commons Atribuição 4.0 Internacional (CC BY 4.0), https://creativecommons.org/licenses/by/4.0/. Ao compartilhar esses materiais, atribua o crédito ao autor e ao Utility Resilience Commons, inclua o link da licença e indique suas alterações. Materiais de terceiros mantêm seus próprios termos.
