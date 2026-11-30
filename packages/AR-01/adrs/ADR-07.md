# ADR-07 Laboratórios cloud como fundação complementar

Decisão de arquitetura da edição inicial.

## Contexto

Uma implementação cloud completa de OT seria inadequada ao objetivo. Há valor em reproduzir controles básicos de uma área de ensaio sem inventar equivalências.

## Decisão

Criar três raízes Terraform independentes: rede privada, subnet fechada, zona DNS privada e storage vazio com proteção pública e versionamento. Não criar VMs, AD, PKI de produção, VPN, workloads industriais ou vínculo a ambientes reais.

## Alternativas

- **Somente desenho cloud:** Menor trabalho; menos inspecionável por outros arquitetos.
- **Fundação mínima separada por provedor:** Escolhida; configuração legível, sem módulo multicloud que esconda diferenças.
- **Aplicação e serviços gerenciados completos:** Adiada até definição de custos, identidades, acesso ao data plane e autorização de laboratório.

## Custos e consequências

Azure storage sem endpoint privado está intencionalmente inacessível no data plane. AWS/GCP têm APIs públicas autenticadas: bloqueio de acesso público não significa perímetro privado. Não são backups operacionais. DNS e plano de controle continuam dependentes do provedor.

## Condição de revisão

Revisar schema/API, políticas herdadas, IAM, dados e custos antes do apply. Terraform validate/test aprovados com provedores simulados; V08 pendente.

Responsável proposto: arquiteto de infraestrutura de TI. Revisor OT: não designado.

## Sonda opcional

A variável `deploy_probe` habilita uma VM de laboratório para observar DNS, rede, identidade e restauração. Ver ADR-09.
