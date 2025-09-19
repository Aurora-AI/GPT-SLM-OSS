Para garantir a estabilidade e a qualidade do nosso repositório, é fundamental que todas as contribuições sigam um processo de validação padronizado antes da abertura de um Pull Request. As recentes reestruturações, incluindo a adoção de um poetry.lock agnóstico de GPU, tornam este processo ainda mais crítico.

# Guia de Contribuição e Boas Práticas para o Ecossistema Aurora

Obrigado por contribuir para o Ecossistema Aurora. Para garantir que a sua contribuição possa ser integrada de forma rápida e eficiente, por favor, siga este checklist de validação antes de submeter o seu Pull Request.

## Checklist de Validação Local Obrigatório

### 1) Sincronize a sua Branch com a `main`

A nossa branch `main` é a nossa única fonte da verdade e recebe atualizações frequentes (correções de CI, atualizações de dependências, etc.). Fazer o rebase da sua branch garante que o seu trabalho está alinhado com o estado mais recente do projeto.

```bash
# 1. Garanta que a sua cópia local da 'main' está atualizada
git checkout main
git pull origin main

# 2. Volte para a sua branch de trabalho
git checkout SUA_BRANCH

# 3. Faça o rebase da sua branch sobre a 'main' mais recente
git fetch origin
git rebase origin/main
```

### 2) Instale as Dependências Corretamente

O nosso projeto agora utiliza grupos de dependências para separar os ambientes CPU e GPU.

- Para ambientes padrão (CPU-only):

```bash
poetry install --with dev
```

- Para ambientes com suporte a GPU:

```bash
poetry install --with dev,gpu
```

Nota: se tiver problemas com dependências NVIDIA/CUDA durante a instalação num host sem GPU, verifique se instalou com o grupo correto (`dev` sem `gpu`) e informe-nos com a saída de erro. Não adicione dependências GPU ao `requirements.txt` principal — use o grupo `gpu` ou `requirements-gpu.txt` quando aplicável.

### 3) Execute as Verificações de Qualidade e Formatação

Utilizamos `pre-commit` para garantir que todo o código adere aos nossos padrões de estilo e qualidade. A execução e aprovação de todos os hooks é mandatória.

```bash
poetry run pre-commit run --all-files
```

Se algum hook modificar ficheiros, adicione essas alterações ao seu commit:

```bash
git add -A
git commit --amend --no-edit
# ou crie um novo commit com as correções
```

### 4) Execute a Suíte de Testes

Garanta que as suas alterações não introduziram regressões e que os novos testes (se aplicável) passam com sucesso.

```bash
poetry run pytest
```

### 5) Pré-submit checklist (resumo rápido)

- [ ] Rebase feito sobre a `main` atual
- [ ] Dependências instaladas com o grupo correto (`dev` ou `dev,gpu`)
- [ ] `pre-commit` executado e todos os hooks passaram
- [ ] Testes relevantes executados e passam
- [ ] Nenhum arquivo binário desnecessário foi adicionado ao PR (ex.: arquivos grandes em `Outros.txt`)

Apenas após a conclusão bem-sucedida de todos estes passos, o seu Pull Request estará pronto para ser aberto.

## Dicas para PRs grandes

Se a sua PR for grande (muitos ficheiros renomeados/reestruturados), considere:

- Dividi-la em PRs menores (por funcionalidade).
- Fazer rebase frequente na `main` para reduzir conflitos.
- Se precisar de assistência para rebase ou resolução de conflitos após a reestruturação, mencione `@Aurora-AI` no comentário do PR ou abra uma Issue pedindo ajuda.

Obrigado por contribuir!
