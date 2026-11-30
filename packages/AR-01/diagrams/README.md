# Diagramas editáveis

Edite os arquivos `.dot` em qualquer editor de texto e renderize com Graphviz:

```bash
dot -Tsvg 02-arquitetura-tecnica.dot -o 02-arquitetura-tecnica.svg
```

SVG também é editável em Inkscape. DOT é a fonte canônica. Linhas tracejadas representam caminhos condicionais ou interfaces a validar, não conexões implantadas. I-01 encerra acesso de terceiros; I-02 separa o núcleo da zona intermediária; I-03 marca interfaces com OT e não constitui autorização de corte. O desenho não reproduz nenhuma utility real. Os três diagramas têm propósitos distintos: leitura não técnica, fronteiras de arquitetura e sequência de bootstrap.

## Laboratório cloud

- `04-laboratorio-cloud-tecnico` (técnico) e `05-laboratorio-cloud-simplificado` (leitor não especialista): laboratório cloud com a sonda opcional (ADR-09). Linha tracejada vermelha = caminho que deve falhar (C03). Z4 continua sem conexão com Z0–Z3.
- Leitura para não especialistas da arquitetura local: 01; técnica: 02 e 03.
