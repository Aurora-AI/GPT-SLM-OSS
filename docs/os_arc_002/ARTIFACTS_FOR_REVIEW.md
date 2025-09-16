# ARTIFACTS_FOR_REVIEW.md

Este documento lista os patches presentes em `artifacts/dupdiff/` que precisam de revisão manual pela liderança (OS-ARC-20250916-006). Para cada patch inclui: nome do ficheiro, caminho de origem/destino observado no diff, e um resumo curto do tipo de alteração.

IMPORTANTE: esta OS requer que cada ficheiro seja inspecionado pela equipe de domínio para decidir se a lógica será portada manualmente para a nova estrutura.

---

## Sumário de patches (lista)

<!-- gerado automaticamente -->

1. `__init__.py.patch` — src: `src/aurora_platform/__init__.py` -> dest aparente: `src/aurora_platform__merge_candidates/aurora_platform_dash_src/__init__.py`.
   - Resumo: marcação/ajuste do pacote top-level `src/aurora_platform` (transformação de package stub/placeholder).

2. `api____init__.py.patch` — src: `src/aurora_platform/api/__init__.py` -> dest: `src/aurora_platform__merge_candidates/aurora_platform_root/api/__init__.py`.
   - Resumo: re-export de roteador `pilares_router`; criação de stub `__all__`.

3. `api___init__.py.patch` — src: `aurora-core/src/aurora_platform/api/__init__.py` -> dest: `aurora_platform/api/__init__.py`.
   - Resumo: mesma re-export de `pilares_router` aplicada na versão consolidada.

4. `api__v1__api.py.patch` — modifica `src/aurora_platform/api/v1/api.py`.
   - Resumo: ordenação e inclusão de routers (auth, knowledge, profiling, two-factor, etp) — mudanças compatíveis/formatantes.

5. `api__v1__endpoints____init__.py.patch` — modifica `src/aurora_platform/api/v1/endpoints/__init__.py`.
   - Resumo: reordenação de imports, comentário sobre integração do crawler; lista `__all__` atualizada.

6. `api_v1_endpoints_etp_router.py.patch` — patch para `aurora_platform/api/v1/endpoints/etp_router.py`.
   - Resumo: endpoint `/generate` (ETP) com correção na chamada ao serviço `ETPGeneratorService` (principalmente cleanup/normalização do arquivo).

7. `api_v1_endpoints_browser_router.py.patch` — `browser_router` endpoint; rotina de summarization.
   - Resumo: muda apenas formatação e bloco try/except (no essencial, mantem lógica).

8. `api_v1_endpoints_ingestion_router.py.patch` — `ingestion_router`.
   - Resumo: simplificação de validações Pydantic (redução de validators), alteração de mensagens de erro e tratamento de exceções; implica perda/alteração de validações que precisam validação de produto.

9. `api_v1_endpoints_profiling_router.py.patch` — `profiling_router`.
   - Resumo: reestruturação do arquivo, mantém endpoint desativado, mudanças cosmetic/estruturais.

10. `api_v1_endpoints_two_factor_router.py.patch` — two-factor routes.
    - Resumo: ajuste de import reordenado (movimenta `get_session` import), conserva funcionalidade.

11. `api_v1_etp_router.py.patch` — router ETP no top-level `api/v1`.
    - Resumo: normalização do import e do try/except no endpoint de geração ETP.

12. `clients_factories_llm_factory.py.patch` — `clients/factories/llm_factory.py`.
    - Resumo: remoção de checks de permissões e user_context; simplificação da assinatura `get_adapter(adapter_name, config)`; segurança e autorização foram movidas/alteradas (isto pode impactar fluxos de autorização).

13. `core___init__.py.patch` — package core `__init__` stub transformado.
    - Resumo: simplificação para transformar diretório em package; atenção: re-exports removidos.

14. `core_config.py.patch` — `core/config.py` (grande arquivo de settings).
    - Resumo: reestruturação do `Settings` com `pydantic-settings`; mantém a maioria dos campos mas pode alterar `env_file`/carregamento; precise de validação em staging.

15. `core_db.py.patch` — `core/db.py`.
    - Resumo: remoção de helpers de compatibilidade e alterações nas configurações de pool; impacto potencial em testes que esperam `create_db_and_tables`.

16. `core_jwt_blacklist.py.patch` — `core/jwt_blacklist.py`.
    - Resumo: remoção de logging/try-excepts nas operações Redis, assume conexão direta e simplifica fallback — pode mascarar erros de conectividade.

17. `core_security.py.patch` — `core/security.py`.
    - Resumo: converte funções de permissão para dependência FastAPI `get_current_user` usando `oauth2_scheme` e `verify_token`; alteração de contrato que requer revisão de integração (poderá afetar endpoints que esperam `require_permission`).

18. `dependencies.py.patch` — `dependencies.py`.
    - Resumo: pequenas reordenações de imports; sem impacto funcional crítico.

19. `modules_crawler_ingestion___init__.py.patch` — `modules/crawler/ingestion/__init__.py`.
    - Resumo: adiciona exportações explícitas (`load_pdf`, `load_docx`, `load_xlsx`).

20. `modules_crawler_ingestion_loaders.py.patch` — `modules/crawler/ingestion/loaders.py` (novo código grande).
    - Resumo: implementação consolidada/robusta para loaders (OCR/table extraction), adiciona `DoclingLoader` shim; importante para integração do crawler — requer validação por time de ingestão.

21. `routers_system_router.py.patch` — `routers/system_router.py`.
    - Resumo: normalização/format changes; endpoint `harmony-echo` permanece inalterado.

22. `schemas_harmony_schema.py.patch` — esquema Harmony (não detalhado aqui).
    - Resumo: (veja patch) — validar compatibilidade de schemas com consumidores.

23. `services_agent_profiling_service.py.patch` — profiling service.
    - Resumo: ajustes no serviço de profiling (provavelmente stubbed/disabled).

24. `services_auth_service.py.patch` — auth service.
    - Resumo: mudanças sensíveis em verificação de token/fluxos auth; requer validação por security owner.

25. `services_etp_service.py.patch` — etp service.
    - Resumo: normalizações de API interna usada por endpoints ETP.

26. `services_openai_service.py.patch` — openai integration.
    - Resumo: ajustes em client usage; validar keys e compatibilidade.

27. `services_youtube_transcript_extraction_service.py.patch` — youtube transcript service.
    - Resumo: revisão do pipeline de extração; precisa de validação por data/integracao.


---

## Instruções para revisão manual (passo a passo)

1. Para cada ficheiro listado acima, o responsável de domínio (por ex. Segurança, Crawler, Ingestão, API) deve abrir o patch correspondente em `artifacts/dupdiff/` e validar:
   - Se a lógica antiga deve ser portada manualmente para o novo local.
   - Se a nova versão preserva contratos públicos (funções, classes, signatures, schemas).
   - Se há riscos (removal de checks, mudanças de segurança, simplificações que alteram comportamento).

2. Registar as decisões num comentário de PR ou num ficheiro de acompanhamento (por exemplo `docs/os_arc_002/REVIEW_DECISIONS.md`) com o formato:
   - `PATCH_FILE: DECISION (portar/manual/descartar) - OWNER - RAZÃO`

3. Após as decisões, executar o rebase da branch `feat/arc-001-consolidate-architecture` sobre `main`, aplicar manualmente as portas e rodar o script de hardening `bash scripts/os_arc_004.sh`.

---

### Contatos e responsáveis sugeridos
- Segurança/Auth: @team-security
- Ingestão/Crawler: @team-crawler
- APIs e Endpoints: @team-api
- Infra/DB: @team-db

---

Arquivo gerado automaticamente pelo agente para a OS-ARC-20250916-006.
