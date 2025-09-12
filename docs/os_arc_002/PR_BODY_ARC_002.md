Title: refactor(ARC-002): Consolidação da Arquitetura - Fase 1 Concluída

Resumo:
Esta PR contém o resultado da Fase 1 da OS-ARC-002: consolidação da arquitetura do monorepo.

O que foi feito:
- Foram movidos os ficheiros únicos de `aurora_platform/` e `backend/app/` para o directório canónico `aurora-core/src/aurora_platform/`.
- Para arquivos duplicados, a versão do destino (`aurora-core`) foi preservada e patches de diferença foram gerados em `artifacts/dupdiff/` para análise manual.

Artefatos:
- Patches de conflito: `artifacts/dupdiff/` (33 arquivos .patch)
- Relatórios de análise: `docs/os_arc_001/`
- Script de execução: `scripts/os_arc_002_f1.sh`
- Documento da OS: `docs/os_arc_002/OS-ARC-002-F1.md`

Checklist para revisão (cada item deve ser revisado e marcado):
- [ ] Confirmar que a versão no destino (`aurora-core/src/aurora_platform/`) é a desejada para cada patch.
- [ ] Aplicar manualmente o patch quando necessário e resolver conflitos de forma contextual.
- [ ] Atualizar testes e documentação conforme necessário.
- [ ] Marcar responsável pela revisão em cada patch (ex.: @team-core, @team-kg, etc.)

Como validar localmente:
1. Checkout da branch: `git checkout feat/arc-001-consolidate-architecture`
2. Abrir `artifacts/dupdiff/` e revisar os `.patch`.
3. Para aplicar um patch manualmente (exemplo):
   - `git apply artifacts/dupdiff/<patch_name>.patch --reject --whitespace=fix`
   - Revisar `.rej` e resolver manualmente.
   - `git add` e `git commit` as correções.

Solicito a abertura do PR para que a equipa faça a revisão humana dos patches gerados.
