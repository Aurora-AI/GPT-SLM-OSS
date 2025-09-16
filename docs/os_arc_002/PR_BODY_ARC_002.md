## Sumário da Épica de Refatoração (OS-ARC-002 a OS-ARC-005)

Este Pull Request é a culminação de um esforço intensivo de refatoração para eliminar a dívida técnica estrutural, estabilizar a base de código e estabelecer uma única "fonte da verdade" para a arquitetura do projeto.

O estado da branch é agora considerado estável, limpo e pronto para revisão.

### Trabalho Executado

A branch foi estabilizada através da execução de múltiplas Ordens de Serviço:

- OS-ARC-002: Consolidação inicial da estrutura de código, movendo arquivos e gerando patches para conflitos.
- OS-ARC-003: Estabilização da base de testes, removendo hacks de `sys.path` e alinhando o CI com as melhores práticas.
- OS-ARC-004 (Commit `c13d095f`): Saneamento de qualidade do código, aplicando `ruff --fix` e verificações de tipos (mypy) com exclusões pertinentes.
- OS-ARC-005 (Este PR): Integração do script de saneamento de qualidade diretamente no pipeline de CI, garantindo que este nível de qualidade seja mantido para todos os futuros commits.

### Estado Final

- Testes: A suíte completa do `pytest` executa e passa (com skips controlados onde aplicável).
- Qualidade: O código está em conformidade com as regras do `ruff` e passa na verificação de tipos do `mypy` (com exclusões para código gerado/legado).
- CI: O workflow de Integração Contínua foi fortalecido com um passo de saneamento que valida a qualidade em cada execução.

### Ação para os Revisores

1. Revisar as alterações de código, focando nos shims de compatibilidade e nas correções aplicadas.
2. Verificar os patches gerados na fase inicial (em `artifacts/dupdiff/`) para garantir que nenhuma lógica crítica foi perdida na fusão.
3. Aprovar o PR para permitir a integração desta base de código estável na `main`.

Este merge irá desbloquear o desenvolvimento futuro, permitindo que a equipe construa sobre uma fundação sólida e previsível.
