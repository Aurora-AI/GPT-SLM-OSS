# Instruções para Atualização das Regras de Proteção do Branch `main`

**Objetivo:** Sincronizar os "required status checks" com os novos workflows de CI para desbloquear a PR #81 e futuras integrações.

**Tempo Estimado:** 5 minutos.

---

### Passo a Passo

1.  **Aceder às Configurações de Branch:**
    * Navegue para: https://github.com/Aurora-AI/Aurora-Plataform/settings/branches

2.  **Editar a Regra para o Branch `main`:**
    * Localize a regra de proteção de branch para `main` e clique em **"Edit"**.

3.  **Atualizar os Status Checks Obrigatórios:**
    * Vá até à secção **"Require status checks to pass before merging"**.
    * **A. Remover os Checks Obsoletos:** Na lista de checks, procure e remova (clicando no 'x') os seguintes nomes de jobs que já não existem:
        * `Aurora CI/CD - Lint / lint`
        * `CI - test / tests`
        * `CI Aurora-Plataforma / build-and-test`
        * `Qdrant Health / qdrant-health`
    * **B. Adicionar os Novos Checks Válidos:** Na caixa de pesquisa "Search for status checks", procure e selecione os seguintes nomes de jobs:
        * `CI Aurora-Core / call-ci-template / build-and-test`
        * `CI Aurora-Crawler / call-ci-template / build-and-test`
        * `tests / unit-tests`
        * `Qdrant Health / health-check`

4.  **Guardar as Alterações:**
    * Role até ao final da página e clique em **"Save changes"**.

### Validação
Após guardar, navegue de volta para a Pull Request #81. Os status que antes estavam em "Expected" devem ter desaparecido.
