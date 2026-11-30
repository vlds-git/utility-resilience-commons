# ADR-02 Identidade local e acesso de bootstrap

Decisão de arquitetura da edição inicial.

## Contexto

Acesso ao console ou ao backup não pode depender de um diretório que está dentro do host ainda desligado.

## Decisão

Manter credenciais locais de emergência para console, rede e recuperação, sob dupla custódia. Para aplicações compatíveis, propor diretório local separado, sem trust obrigatório com identidade corporativa ou IdP cloud. Usar contas individualizadas no uso normal.

## Alternativas

- **Cache de credenciais corporativas:** Não escolhido como mecanismo primário: expiração, máquinas novas e contas de serviço podem falhar.
- **Diretório dedicado sem trust:** Escolhido conceitualmente; política, recuperação de forest e compatibilidade ainda a validar.
- **Somente contas locais por sistema:** Útil no bootstrap e em escopo pequeno; escala mal e dificulta revogação consistente.

## Custos e consequências

Há custo de operação, licença quando aplicável e manutenção de credenciais. MFA local/offline precisa ser compatível com o produto; não presumir que tokens cloud funcionam desconectados. O bearer token do laboratório é somente fixture.

## Condição de revisão

V02 deve testar novo login, expiração, conta bloqueada, conta de serviço e recuperação completa do diretório. Não promover cached login a prova de autonomia.

Responsável proposto: arquiteto de infraestrutura de TI. Revisor OT: não designado.
