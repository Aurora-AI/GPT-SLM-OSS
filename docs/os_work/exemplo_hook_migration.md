Resumo
======

O hook local de `pre-commit` que bloqueava commits contendo blocos marcados com `EXEMPLO_GUARD` foi removido do arquivo `.pre-commit-config.yaml` e do script `scripts/install-hooks.sh`.

Motivação
---------
- O hook estava causando bloqueios recorrentes e exigindo `--no-verify` em commits críticos.
- A verificação foi considerada não-crítica para a cadência de desenvolvimento e foi movida para CI.

O que foi alterado
------------------
- Removido o hook `block-example-copy` de `.pre-commit-config.yaml`.
- `scripts/install-hooks.sh` foi simplificado e não instala mais o `pre-commit` que bloqueava EXEMPLO_GUARD.
- A verificação continua ativa em CI pelo workflow `.github/workflows/exemplo-guard.yml`.

Como isso afeta desenvolvedores
-------------------------------
- `git commit` não será mais bloqueado por detecção local de blocos `EXEMPLO_GUARD`.
- A verificação ocorrerá durante a execução de CI na abertura de PR. Se o CI detectar marcadores `EXEMPLO` no diff, a PR falhará e o autor deverá remover os blocos ou abrir exceção deliberada.

Recomendações operacionais
-------------------------
- Para commits urgentes que precisem de bypass consciente, as orientações existentes permanecem: adicione `[skip-exemplo-check]` na mensagem do commit ou use a flag de CI apropriada.
- Considere abrir uma issue para discutir adição futura de uma verificação local opt-in, se desejado.

Referências
----------
- Workflow CI: `.github/workflows/exemplo-guard.yml`
