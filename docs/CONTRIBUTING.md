# Contributing — Aurora

Bem-vindo(a)! Este documento descreve regras de governança que reforçam a qualidade de engenharia e a higiene do repositório.

## 1) Patches (`*.patch`)
- **Não** commitar arquivos `.patch` na raiz do repositório.
- Use **`docs/patches/`** para arquivamento permanente **ou** publique como **GitHub Release asset**.
- O workflow `guard-patch-files.yml` bloqueia PRs com `.patch` na raiz.

## 2) Workflows (GitHub Actions)
- Todo PR e push roda o **lint de workflows**:
  - [`actionlint`](https://github.com/rhysd/actionlint) para validação sintático/semântica.
  - `yamllint` para estilo de YAML (linha até 140 col.).
- **Não** crie/edite workflows sem rodar o lint localmente quando possível.

## 3) Smoke test mínimo
- Mudanças “config-only” ainda passam por um **smoke test básico**:
  - Import do app do Crawler e presença da rota `/healthz`.
  - Isso evita regressões silenciosas na inicialização do projeto.

## 4) Padrões de mensagem de commit
- Use o escopo: `feat|fix|chore|ci|docs|test(scope): summary`.
  - Ex.: `ci(actions): add actionlint and yamllint job`

## 5) Versionamento e Releases
- Marque marcos importantes (ex.: *Week 3 Final*) com **tags anotadas** e **Releases**.
- Inclua resumo no `CHANGELOG.md`.

## 6) Contato
- Dúvidas: abra uma **Discussion** ou issue com o rótulo `governance`.

---

Obrigado por mantermos o repositório saudável e auditável. 💜
