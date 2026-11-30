# ADR-09 Sonda sintética e caminho privado de dados no laboratório cloud

Decisão de arquitetura da edição inicial.

## Contexto

A observação do comportamento exige um cliente de teste com caminho de dados até o armazenamento. Planos Terraform e testes com mocks não comprovam DNS efetivo, bloqueio de saída, autenticação ou restauração. O requisito do projeto pede laboratórios com funcionalidade verificável, sem simular controle industrial e sem custo não autorizado.

## Decisão

Acrescentar, sob a variável `deploy_probe` (padrão `false`), uma VM sintética por provedor que:

- não tem IP público, regra de entrada nem chave de acesso utilizável (Azure exige chave pública, mas não há caminho de entrada);
- ocupa 10.77.10.10, o endereço já publicado em `recovery.ar01.test`;
- usa identidade gerenciada restrita ao storage do laboratório (Azure: papel de dados no contêiner `probe`; AWS: papel com Get/Put apenas em `probe/*`, sem Delete; GCP: conta de serviço com `roles/storage.objectUser` no bucket);
- alcança o storage apenas por caminho privado: private endpoint (Azure), gateway endpoint com política restrita ao bucket e negação de Get/Put fora do endpoint (AWS), Private Google Access com rotas e egress limitados às faixas publicadas (GCP);
- executa uma vez, no primeiro boot, `iac/shared/probe/probe.py` (somente biblioteca padrão Python, sem download de pacotes) e publica o resultado entre marcadores no console serial.

Verificações: C01 nome privado resolve para o endereço esperado; C02 nome inexistente não resolve; C03 nenhuma conexão TCP de saída para a internet; C04 resolução pública **observada** (exceção de DNS de plataforma, não aprovada nem reprovada); C05 escrita e leitura autenticadas; C06 leitura anônima negada; C07 versão corrente corrompida detectada por hash e versão anterior restaurada.

## Alternativas

- **Bastion/SSM/IAP para acesso interativo:** rejeitado; abre caminho de entrada ou exige endpoints adicionais cobrados.
- **SDKs/CLIs dos provedores na VM:** rejeitado; exigiria download de pacotes com saída para a internet. A assinatura SigV4 foi implementada em biblioteca padrão e verificada contra o vetor publicado da AWS [S15].
- **Manter apenas a fundação:** preservado como padrão; insuficiente para o requisito funcional.
- **Função serverless no lugar de VM:** adiado; modelos de rede e identidade diferem mais entre provedores e reduziriam a comparabilidade.

## Custos e consequências

Cobrança de VM, disco, private endpoint (Azure), zonas DNS e operações de storage enquanto existir. O resultado depende do plano de controle (leitura do console) — coerente com Z4 ser laboratório, incoerente com qualquer uso como evidência de isolamento. A política de bucket AWS impede leitura/escrita de objetos fora do endpoint também para o operador; listagem e exclusão continuam possíveis para permitir desmontagem. No GCP não há perímetro VPC Service Controls: principais autorizados acessam o bucket fora da VPC.

## Condição de revisão

Antes do apply: `terraform validate/test` aprovados, custo estimado e aprovado, conta descartável confirmada. Após o apply: `collect` com veredito `ok`, `denied` registrado, destruição e inventário. Reavaliar se algum provedor alterar faixas de PGA, exceções de plataforma (S06–S08) ou comportamento de console serial.

Responsável proposto: arquiteto de infraestrutura de TI. Revisor OT: não aplicável (sem conexão a Z0–Z3).

**Revisão 1.0.0:** no Azure a identidade da sonda é *user-assigned*, criada e autorizada antes da VM; a sonda solicita o token com o `client_id` dessa identidade.
