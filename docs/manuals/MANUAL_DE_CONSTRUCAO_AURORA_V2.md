# Manual de Construção Aurora, Versão 2.0: O Protocolo Production-First

## 1. Preâmbulo

Este documento estabelece a nova referência normativa-operacional para construção de software no ecossistema Aurora. O Manual de Construção Aurora v2.0: O Protocolo Production-First consolida instruções, comandos, critérios, padrões e boas práticas para desenvolver serviços, bibliotecas e ferramentas dentro do monorepo aurora-plataform. Seu objetivo central é implementar a cultura Production-First no desenvolvimento Aurora: eliminar a reatividade (evitando “remendos” de última hora), garantir builds reproduzíveis e elevar a confiabilidade de todos os componentes do sistema desde o primeiro commit. Em outras palavras, cada projeto deve ser tratado desde o início como pronto para produção – com estrutura de código adequada, dependências bem definidas, testes abrangentes, containerização consistente e integração contínua automatizada.

Ao seguir rigorosamente este manual, as equipas de desenvolvimento asseguram que todas as entregas sejam consistentes, estáveis e alinhadas com os princípios estratégicos definidos no Códice Aurora GitHub. Este manual torna-se, portanto, a nova fonte de verdade operacional do ecossistema Aurora (em analogia à autoridade do Códice) GitHub. É obrigatório que todo novo módulo ou alteração significativa no monorepo siga as fases definidas aqui – do planejamento inicial à integração contínua – garantindo que “o produto final esteja pronto para produção já na primeira entrega.” O processo de construção está organizado em quatro fases sequenciais: Fase 1: Estruturação e Dependências (O Contrato), Fase 2: Desenvolvimento e Testes Locais (A Lógica), Fase 3: Containerização e Validação de Build (O Pacote) e Fase 4: Integração Contínua e Finalização (A Confirmação). Cada fase apresenta diretrizes normativas específicas, detalhadas a seguir.

## 2. Fase 1: Estruturação e Dependências (O Contrato)

A Fase 1 define o "contrato" estrutural do projeto – onde e como o código residirá e quais dependências ele declara. O foco é criar uma base padronizada que facilita a manutenibilidade e builds consistentes. É obrigatório seguir a estrutura de diretórios acordada e usar o Poetry para gerenciamento de dependências.

### 2.1 Estrutura de Projeto (src-layout em apps/ ou libs/)

Cada novo componente deve ser criado no monorepo sob o diretório adequado: use apps/ para serviços/aplicações deployáveis e libs/ para bibliotecas reutilizáveis. O nome do diretório do projeto deve ser descritivo e seguir convenções de nomenclatura (letras minúsculas, hífen separando palavras se necessário). Dentro do diretório do projeto, é obrigatório utilizar o layout com pasta src/ – todos os códigos fonte Python devem residir em src/<nome_do_pacote>/. Esse “src-layout” garante isolamento do código e evita problemas de importação, reforçando a separação de responsabilidades e facilitando a manutenção GitHub GitHub. Além disso, crie um diretório separado para testes (<projeto>/tests/) fora da pasta src. Essa organização mínima deve estar presente em qualquer novo módulo:

```
meu-projeto/
├── src/
│   └── meu_projeto/         # pacote Python principal (nome em lowercase, underscore se necessário)
│        └── __init__.py
├── tests/                   # testes unitários/integrados
├── pyproject.toml           # gestão de dependências (Poetry)
└── README.md                # documentação básica do projeto
```

Nota: Caso o nome do projeto contenha hífen (ex: aurora-analytica), use underscore para o nome do pacote Python (ex: aurora_analytica em src/) para atender às regras de nomenclatura de módulos em Python.

Para inicializar rapidamente a estrutura básica, pode-se usar o Poetry:

```
# Na raiz do monorepo, navegando para o diretório apropriado
cd apps/  # ou libs/, conforme o caso
# Criar um novo projeto com layout src usando Poetry:
poetry new --src aurora-sample
```

(O comando acima cria a pasta aurora-sample com um pyproject.toml, diretório src/aurora_sample/ e diretório de testes, seguindo o src-layout automaticamente realpython.com.) Em alternativa, pode-se criar a pasta manualmente e executar poetry init dentro dela para gerar o pyproject.toml interativamente.

### 2.2 Inicialização do Pyproject com Poetry

Cada projeto deve possuir um pyproject.toml configurado com o Poetry, definindo nome, versão, descrição, autoria e a versão do Python suportada. É obrigatório direcionar o projeto para Python 3.11+, especificando no pyproject (por exemplo, python = "^3.11" em [tool.poetry.dependencies]). O pyproject gerado pelo poetry new/init deve listar o pacote fonte corretamente. Verifique se o mesmo inclui o mapeamento do pacote para a pasta src – o Poetry normalmente cuida disso ao usar o parâmetro --src (inserindo em [tool.poetry.packages] o pacote com from = "src"). Caso contrário, adicione manualmente, por exemplo:

```
[tool.poetry.packages]
include = "aurora_sample"
from = "src"
```

Isso garante que o pacote dentro de src/ seja encontrado quando instalarmos o projeto.

### 2.3 Declaração de Dependências (produção/runtime vs. desenvolvimento)

Com o pyproject configurado, declare todas as dependências necessárias usando o Poetry. Não é permitido adicionar dependências manualmente fora do Poetry (evite modificar diretamente PYTHONPATH local ou instalar via pip sem refletir no pyproject). Separe claramente as dependências de produção/runtime da aplicação e as de desenvolvimento (utilizadas para testes e ferramentas de apoio):

- Dependências de produção: Inclua em [tool.poetry.dependencies] todas as bibliotecas necessárias para o código funcionar em runtime (por exemplo, frameworks web, ORM, clientes de API etc.). Utilize o comando poetry add para adicioná-las, o que também atualiza automaticamente o poetry.lock. Exemplo: poetry add fastapi pydantic (para um serviço web FastAPI). Versões devem ser definidas com intervalos compatíveis (use o caret ^ ou til ~ conforme apropriado).
- Dependências de desenvolvimento: Inclua em [tool.poetry.dev-dependencies] ou no grupo de dev do Poetry todas as bibliotecas usadas apenas em ambiente de desenvolvimento (por exemplo, frameworks de teste, linters, formatadores, ferramentas de geração de documentação). Use poetry add --group dev <pacote> (ou o atalho -D) para adicioná-las. Exemplo: poetry add pytest --group dev irá colocar o Pytest como dependência de desenvolvimento, não sendo instalada em ambiente de produção.

Após editar ou adicionar dependências, sincronize e bloqueie as versões no ficheiro de lock. Execute:

```
poetry lock --no-update
poetry install
```

Isso garantirá que o lockfile (poetry.lock) seja gerado/atualizado e que todas as dependências (de produção e dev) sejam instaladas no seu ambiente local GitHub. É obrigatório versionar o arquivo poetry.lock no repositório, pois ele assegura builds determinísticos e reprodutíveis, fixando as versões exatas de cada biblioteca. Em resumo, a finalização desta fase deve resultar em um pyproject.toml corretamente preenchido (incluindo todas as dependências do projeto) e num poetry.lock consistente e commitado no monorepo.

Resumindo – Checklist do Contrato: Projeto criado em apps/ ou libs/ conforme o tipo, estrutura de diretórios seguindo o padrão (código em src/, testes separados), pyproject.toml inicializado com Poetry (nome do pacote e versão de Python corretos) e todas as dependências do projeto declaradas via Poetry (dev vs. produção separadas). A build local de dependências (poetry install) deve completar sem erros, produzindo um ambiente isolado pronto para desenvolvimento.

## 3. Fase 2: Desenvolvimento e Testes Locais (A Lógica)

Nesta fase, implementa-se a lógica do módulo seguindo as boas práticas de codificação e garante-se que tudo funciona em ambiente local, com testes abrangentes. O foco aqui é desenvolver com qualidade, validando a correção do código e preparando-o para produção.

### 3.1 Instalação em modo editável e ambiente de desenvolvimento

No diretório do projeto, ative o ambiente virtual do Poetry e instale o pacote local em modo editable. Execute poetry install para preparar o ambiente de desenvolvimento – este comando instalará todas as dependências listadas (produção e dev) e também registrará o próprio projeto no ambiente (permitindo importar o pacote meu_projeto diretamente durante o desenvolvimento). Ao final, você deve conseguir entrar no shell do Poetry (poetry shell) ou executar comandos via poetry run. Por exemplo, verifique a versão do pacote ou liste as dependências instaladas:

```
# Entrar no shell virtual do Poetry (opcional)
poetry shell
# Verificar versão do Python e do pacote instalado
python --version && python -c "import meu_projeto; print(meu_projeto.__name__)"
```

O comando acima não deve falhar – se ocorrer um ModuleNotFoundError, é indicativo de falha na configuração do pyproject.toml (p.ex., pacote não incluído corretamente no src). Nesse caso, volte à Fase 1 para corrigir a configuração do pacote.

### 3.2 Desenvolvimento da lógica modular

Implemente a funcionalidade do projeto dentro do pacote em src/. Boas práticas de organização modular devem ser seguidas estritamente: cada submódulo ou camada do projeto deve ter responsabilidade clara. Por exemplo, num serviço web, pode-se separar roteadores de API, esquemas de dados, modelos de negócio e serviços em subpacotes (api/, schemas/, models/, services/, etc.) GitHub. Evite arquivos monolíticos – prefira dividir o código em módulos coesos e coesos. Não é permitido espalhar lógica de negócio em notebooks ou scripts soltos; todo código relevante deve residir no pacote principal, com funções e classes bem definidas.

Durante o desenvolvimento, mantenha o código alinhado com os padrões de estilo do Aurora: siga as convenções PEP8 e utilize ferramentas automáticas de formatação e linting. É altamente recomendável configurar no seu ambiente ferramentas como Black e Ruff (já incluídas nas dependências de dev padrão do projeto) para formatar o código e detectar problemas estéticos ou erros comuns. Antes de cada commit, formate o código com o Black e corrija warnings apontados pelo Ruff/Flake8. Código que não atenda ao padrão de formatação estabelecido (Black, Ruff etc.) não será aceito GitHub. Esses padrões garantem consistência e facilitam a revisão.

Adicionalmente, utilize typing (anotações de tipo em funções e classes) sempre que possível para melhorar a legibilidade e ajudar na detecção precoce de erros. Adicione docstrings nas funções públicas explicando seu propósito, especialmente em bibliotecas. Se o projeto requer variáveis de configuração (como chaves de API, endpoints externos, credenciais), não as fixe no código; em vez disso, use o sistema de configuração padrão da Aurora – por exemplo, utilize Dynaconf e Pydantic Settings para gerir configurações multi-ambiente GitHub. Isso permite carregar valores de config via ficheiros .toml ou variáveis de ambiente, mantendo segredos fora do código e facilitando a configuração em produção. Lembre-se: não é permitido versionar segredos ou credenciais sensíveis no repositório, nem mesmo em commits temporários.

### 3.3 Testes locais (unitários e integração)

Desenvolva uma suíte de testes automatizados robusta à medida que implementa a lógica. É obrigatório incluir testes unitários cobrindo as funcionalidades críticas do módulo. Coloque-os no diretório tests/, espelhando a estrutura dos módulos (por exemplo, tests/test_services.py para src/<projeto>/services.py). Use nomes iniciados por test_ e as convenções do Pytest. Para executar os testes localmente, utilize o Poetry:

```
poetry run pytest
```

Esse comando deve ser executado regularmente durante o desenvolvimento para garantir que nenhuma regressão foi introduzida. Todos os testes devem passar antes de avançar de fase GitHub. Idealmente, execute também com opções mais verbosas ou específicas conforme necessário (por exemplo, poetry run pytest -vv para detalhes). Erros ou falhas nos testes devem ser corrigidos imediatamente – não é aceitável prosseguir com código quebrando testes.

Além dos testes unitários, se aplicável, escreva testes de integração para partes que interagem com outros serviços ou banco de dados. Por exemplo, se o projeto inclui uma API, um teste de integração pode levantar a aplicação (usar pytest com fixtures do FastAPI, por ex.) e verificar endpoints. Garantir que componentes interagem conforme o esperado em ambiente controlado aumenta muito a confiança no sistema.

A cobertura de testes deve ser mantida em um nível adequado. Não há um número fixo obrigatório neste manual, mas espera-se que toda funcionalidade crítica tenha testes associados e que a cobertura global não diminua de forma significativa. Pull requests serão avaliados quanto à suficiência dos testes GitHub; alterações sem testes correspondentes ou com cobertura insuficiente poderão ser rejeitadas. Utilize ferramentas como pytest-cov para medir cobertura localmente, se necessário, visando cobrir ao menos os casos principais.

### 3.4 Revisão de qualidade local

Antes de concluir esta fase, assegure-se de que o projeto está saudável localmente: todos os testes passam, não há lint errors pendentes (execução de poetry run flake8 limpa, por exemplo), e o código está formatado. Verifique também se não restaram TODOs críticos ou código morto. Uma boa prática é rodar os comandos de qualidade configurados (se existir um make lint ou similar, ou manualmente poetry run ruff . e poetry run black . para formatar). Resumindo, o resultado da Fase 2 deve ser um código bem estruturado e testado, pronto para ser empacotado/deployado.

Resumindo – Checklist de Lógica: Ambiente Poetry instalado corretamente (pacote local disponível em modo editável), código desenvolvido segundo padrões (modularização, configurações externas, estilo de código limpo), testes automatizados abrangentes escritos e aprovados (poetry run pytest executando sem falhas) GitHub, e nenhuma pendência de formatação ou lint. O projeto deve, ao fim desta fase, demonstrar em ambiente de desenvolvimento que “funciona conforme o esperado” e possui qualidade interna suficiente para seguir adiante.

## 4. Fase 3: Containerização e Validação de Build (O Pacote)

Na Fase 3, preparamos o pacote de deployment do projeto – normalmente um container Docker – e validamos que a aplicação pode ser construída e executada num ambiente limpo de forma reproduzível. O resultado desta fase é um artefato (imagem Docker) que encapsula o software pronto para produção, com todas as dependências incluídas e verificadas. Também tratamos aqui de detectar e corrigir quaisquer falhas de build, garantindo que nada ficou faltando no “pacote”.

### 4.1 Dockerfile padronizado (Poetry-friendly com healthcheck)

Cada serviço deve incluir um Dockerfile no seu diretório, seguindo o padrão canônico Aurora para containers Python. Este Dockerfile descreve como construir a imagem Docker de produção do serviço. Abaixo está um exemplo comentado de um Dockerfile alinhado com as diretrizes (Python 3.11, uso de Poetry, etc.):

```
# Imagem base mínima com Python 3.11 (slim)
FROM python:3.11-slim

# Configurações de ambiente padrão (não gerar .pyc, stdout sem buffer)
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1

# Path para um ambiente virtual isolado dentro do container
ENV VENV_PATH=/opt/venv

# Criação de um venv e atualização de pip/setuptools dentro dele
RUN python -m venv ${VENV_PATH} && ${VENV_PATH}/bin/pip install --upgrade pip setuptools wheel

# (Opcional) Instalar dependências de sistema necessárias (ex: compiladores, bibliotecas nativas)
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential libpq-dev \
 && rm -rf /var/lib/apt/lists/*
# ^^^ Inclua aqui quaisquer pacotes de SO exigidos (e.g., libpq-dev para PostgreSQL, libxml2 etc.)

# Define diretório de trabalho
WORKDIR /app

# Copia os ficheiros de definição de dependências para o container
COPY pyproject.toml poetry.lock* /app/
COPY requirements.txt /app/

# Instala as dependências Python no venv (usar arquivo de requisitos congelado)
RUN ${VENV_PATH}/bin/pip install --no-cache-dir -r /app/requirements.txt
# ^^^ Neste exemplo, assume-se que 'requirements.txt' foi gerado via Poetry export contendo apenas deps de produção

# Copia o código-fonte do serviço para o container
COPY src/ /app/src/
# (Copie também quaisquer outros arquivos necessários em runtime: ex. arquivos de configuração, migrations, static files, etc.)

# Ajusta PATH e PYTHONPATH para usar o venv e a pasta src
ENV PATH="${VENV_PATH}/bin:${PATH}"
ENV PYTHONPATH="/app/src:${PYTHONPATH}"

# (Opcional) Instrução HEALTHCHECK para verificar se o serviço está no ar
HEALTHCHECK --interval=30s --timeout=5s --start-period=10s CMD curl -f http://localhost:8000/health || exit 1
# ^^^ Garante que o container reportará status unhealthy se a resposta no endpoint /health falhar

# Expõe a porta padrão do serviço (exemplo: 8000)
EXPOSE 8000

# Define o comando de arranque do container (ajuste conforme a aplicação específica)
CMD ["python", "-m", "uvicorn", "meu_projeto.main:app", "--host", "0.0.0.0", "--port", "8000"]
```

No exemplo acima, destacam-se alguns pontos obrigatórios do Dockerfile canônico:

- Base Image: Utilize uma imagem oficial do Python slim (versão 3.11) para reduzir o tamanho e eliminar componentes desnecessários.
- Ambiente Virtual: Crie um venv dentro do container (/opt/venv) e instale as dependências nele. Isso isola as libs Python do ambiente base do container e segue a mesma estrutura do desenvolvimento. Adicione o venv ao PATH para que o Python do venv seja usado por padrão.
- Instalação de Dependências: Copie o pyproject.toml e poetry.lock para o container junto com um arquivo de requisitos exportado. A prática recomendada é gerar um requirements.txt congelado via Poetry (por exemplo, com poetry export -f requirements.txt --without-hashes -o requirements.txt) e usá-lo no Docker. Dessa forma, não é necessário instalar o Poetry no container de produção, e as versões exatas são instaladas com pip. O comando RUN pip install -r requirements.txt deve instalar todas as dependências de produção. Certifique-se de que dependências de desenvolvimento não estejam nesse arquivo (use o parâmetro adequado no poetry export para excluir dev, por padrão elas são excluídas).
- Cópia do Código: Copie somente o necessário para rodar a aplicação – geralmente o diretório src/ com o código, e possivelmente arquivos de configuração, esquemas de BD (migrations) ou estáticos. Evite copiar diretórios não usados em produção (por exemplo, não copie a pasta tests/ para a imagem final).
- Variáveis de Ambiente: Configure PYTHONPATH="/app/src" (como no exemplo) se optar por não instalar o próprio pacote dentro do container. No exemplo, repare que após copiar o código, não foi executado pip install . para instalar o pacote meu_projeto – em vez disso, incluiu-se a pasta src no PYTHONPATH dentro do container. Ambas as abordagens são aceitáveis: ou instalar o pacote no container (via pip install /app após copiar o código) ou ajustar o PYTHONPATH para que o Python encontre o módulo. A segunda abordagem pode ser útil para permitir reloads mais rápidos, mas a primeira assegura que o pacote está realmente instalado (diferença sutil). O importante é: o container deve conseguir importar o módulo do projeto sem erros.
- Healthcheck: Todos os serviços devem fornecer um endpoint de saúde (por convenção, /health) que responda algo (ex. status 200) indicando que a aplicação está viva. Configure a instrução HEALTHCHECK no Dockerfile apontando para esse endpoint (usando curl ou comando equivalente). No exemplo, o healthcheck faz GET em http://localhost:8000/health. Ajuste a porta se sua aplicação usar outra. Isso permite que orquestradores (Docker, Kubernetes) monitorem o container; um container que não passe no healthcheck será marcado como unhealthy, facilitando detecção automática de problemas. Não ter um healthcheck funcional é considerado um desvio das boas práticas.
- Entrypoint/CMD: Defina o comando de inicialização do container. Geralmente, para aplicações web FastAPI usamos o Uvicorn. No exemplo, usamos python -m uvicorn meu_projeto.main:app ... para garantir que o Uvicorn use o Python do venv (alternativamente poderia ser ${VENV_PATH}/bin/uvicorn). Ajuste o módulo main:app para apontar corretamente para a instância da sua aplicação (no caso de FastAPI) ou o comando apropriado se for um worker/daemon diferente. O importante é que ao iniciar o container, a aplicação comece a rodar imediatamente.

### 4.2 Build local da imagem e validação

Com o Dockerfile escrito, é obrigatório testar o build localmente antes de subir quaisquer mudanças. Execute na raiz do projeto (onde está o Dockerfile):

```
docker build -t aurora-sample:dev .
```

Substitua aurora-sample pelo nome do seu serviço. O build local deve concluir sem erros. Isso valida que todos os passos do Dockerfile estão corretos – por exemplo, que não faltam ficheiros em COPY, que o requirements.txt está presente e bem gerado, que nenhuma dependência de sistema está faltando para compilar extensões nativas, etc. Se o build falhar em sua máquina, ele também falhará na CI, portanto corrija imediatamente qualquer problema. Alguns erros comuns e como tratá-los:

- Erro de pacote de sistema ausente: por exemplo, falha ao instalar um pacote Python devido à ausência de uma biblioteca do OS (p. ex. fatal error: ffi.h: No such file or directory ao instalar cffi). Solução: identificar a biblioteca de sistema necessária e adicioná-la na linha de apt-get install do Dockerfile. No exemplo citado, adicionar libffi-dev resolveria. O comentário no Dockerfile canônico já sugere adicionar libs de sistema conforme necessário.
- Erro de dependência Python ausente: se ao arrancar o container a aplicação falha com ModuleNotFoundError para alguma biblioteca, significa que provavelmente essa biblioteca não foi declarada no pyproject.toml/requirements. Solução: voltar à Fase 1 e adicionar a dependência via Poetry, gerar novo lock e reconstruir a imagem. Nunca instale nada manualmente dentro do container sem refletir no pyproject – isso quebraria a reprodutibilidade.
- Aplicação falha ao iniciar no container: se o container constrói mas, ao rodá-lo (docker run), o serviço não sobe corretamente (ex.: crash loop, erro de import, configuração faltante), investigue imediatamente. Solução: use os logs do container para identificar a causa (ex.: variável de ambiente obrigatória não definida? endpoint externo inacessível? falta de migração de BD?). Resolva adicionando configurações padrão ou ajustando o entrypoint. Dica: Para testar rapidamente, pode-se executar um shell no container (e.g. docker run -it aurora-sample:dev bash) e inspecionar o ambiente, ou rodar manualmente o comando de inicialização para depuração.
- Healthcheck falhando: se implementou o /health e adicionou o HEALTHCHECK, verifique rodando o container se ele se torna healthy após iniciar. Use docker ps/docker inspect ou docker container ls para ver o status. Se o healthcheck marcar como unhealthy, corrija o endpoint ou o comando (talvez a URL ou porta esteja incorreta, ou a aplicação não está levantando dentro do prazo). Em caso de aplicações com inicialização lenta, ajuste --start-period do healthcheck para dar tempo.

Para evitar surpresas, é aconselhável incluir smoke tests de build dentro do Dockerfile – pequenos comandos que rodam durante o build para verificar a presença de dependências. O Dockerfile canônico já demonstra isso: após instalar as deps, executa comandos como `python -c "import firebase_admin; ..."` apenas para confirmar que certas libs importam corretamente GitHub. Você pode adaptar para suas dependências críticas, por exemplo: `python -c "import fastapi; import sqlmodel; print('deps OK')"` logo após instalar as libs. Se alguma dependência essencial não estiver instalada, o build falhará aqui, antes de chegar em produção – exatamente o que queremos (falhar cedo). Esses smoke tests não impactam a imagem final de runtime significativamente e aumentam a confiança no build.

Em resumo, ao final da Fase 3 você deve ter: um Dockerfile funcional incluído no projeto, a imagem construindo localmente sem erros, e todas as eventuais falhas de build resolvidas (nenhuma dependência ausente, nenhum passo faltante). A imagem local resultante deve conseguir iniciar a aplicação e responder no healthcheck. Nenhuma entrega deve seguir adiante sem passar por essa validação de build/package local.

Resumindo – Checklist do Pacote: Dockerfile adicionado no projeto, seguindo o padrão recomendado (base Python 3.11 slim, instalação de deps via Poetry/requirements, healthcheck configurado, entrada definida). Build local da imagem realizado e bem-sucedido (sem erros de dependências). Container resultante testado brevemente – aplicação inicia e responde saúde. Quaisquer problemas de build corrigidos nesta fase, garantindo que o pacote está completo e executável em ambiente isolado.

## 5. Fase 4: Integração Contínua e Finalização (A Confirmação)

A Fase 4 verifica, em ambiente de integração contínua, tudo o que foi preparado nas fases anteriores e conclui o processo com qualidade assegurada. Aqui, o código é integrado ao repositório principal através de pull request, passando pelo pipeline de CI/CD e obedecendo às normas finais (mensagens de commit padronizadas, documentação atualizada, etc.). É a “confirmação” de que o produto está pronto para fazer parte da base de código estável.

### 5.1 Pipeline de CI/CD mínima

Todo projeto deve ser acompanhado por configuração de Integração Contínua. No contexto Aurora (utilizando GitHub), isso tipicamente significa um workflow YAML em .github/workflows/ definindo jobs para instalar, testar e buildar o projeto automaticamente a cada push ou PR. É obrigatório que, no mínimo, a CI execute os seguintes passos em cada alteração: instalação das dependências, execução da bateria de testes e build da imagem Docker do serviço. Dessa forma, garante-se que nada foi esquecido – se por algum motivo o desenvolvedor não rodou algo localmente, a pipeline atuará como rede de segurança.

Uma estrutura mínima de CI poderia incluir:

- Checkout do repositório e setup do ambiente Python (versão 3.11.x).
- Instalação do Poetry e das dependências do projeto (ex.: poetry install) em ambiente limpo.
- Execução dos testes automatizados (ex.: poetry run pytest) e possivelmente cálculo de cobertura. Os testes devem passar em ambiente CI exatamente como passaram localmente.
- Build da imagem Docker (ex.: docker build usando o Dockerfile do projeto) e possivelmente push para registro de contêiner (em merges na branch principal). Mesmo que não se publique a imagem em cada PR, é obrigatório que pelo menos se valide o build – falhas aqui indicarão dependências faltantes ou Dockerfile desatualizado, o que precisa ser corrigido antes do merge.
- (Opcional) Linters e formatadores podem rodar na CI também para duplo-check. Idealmente, o código já chega formatado, mas algumas pipelines conferem isso automaticamente (por ex., um job rodando flake8/ruff para garantir conformidade).
- (Opcional) Scanner de segurança ou de qualidade (SAST) conforme políticas internas.

O importante é que a pipeline deve falhar caso qualquer etapa necessária falhe. Não se deve ignorar testes falhando ou builds quebrando – a integração contínua serve exatamente para barrar a promoção de código que não esteja cumprindo os critérios. Uma vez configurada, a CI se torna parte do contrato do projeto: “o build está verde” é pré-requisito para mesclar o código.

### 5.2 Verificações finais antes do merge (Confirmação)

Antes de finalizar a entrega (mergear a feature/serviço para a branch principal), garanta que todas as verificações passaram com sucesso na CI (marcação ✔ verde em testes e build de imagem). Além disso, cumpra os requisitos operacionais complementares:

Commits Semânticos (Conventional Commits): Todas as mensagens de commit devem seguir o padrão Conventional Commits v1.0.0. Isso significa usar um tipo prefixado (feat, fix, docs, style, refactor, etc.), opcionalmente um escopo, seguido de uma breve descrição no imperativo. Exemplos válidos incluem:

```
feat(api): adicionar endpoint de autenticação JWT

fix(docker): corrigir variável de ambiente no Dockerfile

docs: atualizar README com instruções de deploy
```

Seguir esse padrão não é opcional – commits fora do padrão serão rejeitados na revisão. Os tipos mais comuns e seus significados estão documentados (feat = funcionalidade, fix = correção de bug, docs = apenas documentação, style = formatação, refactor = alteração de código sem mudança de funcionalidade, perf = melhoria de desempenho, test = testes, chore = tarefas diversas) GitHub. Este padrão facilita a geração de changelogs e o versionamento semântico da plataforma, além de impor clareza nas mudanças. Revise todos os seus commits antes de pedir merge e faça squash/rebase se necessário para adequar as mensagens.

Documentação e README: É mandatório atualizar ou prover a documentação pertinente antes de concluir a entrega. Para um novo serviço ou biblioteca, inclua um README.md no diretório do projeto descrevendo sua finalidade, principais endpoints (se API), instruções de configuração e uso em desenvolvimento, etc. Se sua mudança altera comportamento de uso, atualize também a documentação central ou comentários nos códigos. Pull requests devem indicar claramente quaisquer atualizações necessárias em documentos. Lembre-se do item no checklist de PR exigindo "documentação atualizada (quando aplicável)" GitHub. Entregas sem a devida documentação podem ser recusadas até serem complementadas.

Checklist de PR: Siga o Checklist para Pull Requests interno antes de solicitar a revisão/merge GitHub. Em resumo: confirme que o código está formatado (Black/Ruff)✅, que todos os testes passam✅ e a cobertura é adequada✅, que a documentação foi ajustada✅, que o título/descrição do PR estão claros✅ e vinculados a alguma issue (se houver)✅, que as mensagens de commit estão semânticas✅ e que nenhum ficheiro sensível ou segredo foi acidentalmente incluído✅ GitHub. Esse checklist reflete os critérios deste manual e deve ser usado ativamente. Qualquer item não atendido é razão para barrar a incorporação da mudança.

### 5.3 Aprovação e Merge

Com tudo passando e checado, solicite a revisão da equipe líder. Espera-se que, ao seguir o manual, a revisão seja célere, focando mais em design da solução do que em problemas operacionais (já endereçados pelas fases anteriores). Após aprovação, faça o merge respeitando o fluxo definido (por ex., squash merge ou rebase conforme a política do repositório). Idealmente, utilize o próprio título do PR (que já deve seguir Conventional Commits) ao fazer squash merge, para manter o histórico limpo. Uma vez na branch principal, o pipeline de CD (deploy contínuo) pode entrar em ação se configurado – ex.: podendo publicar a imagem Docker em registro ou implantar em ambiente de staging/produção. Essas etapas de CD específicas fogem do escopo deste manual, mas vale reforçar: se todas as fases anteriores foram cumpridas, o artefato gerado (imagem, pacote) estará pronto para ser lançado sem surpresas.

Resumindo – Checklist da Confirmação: Pipeline CI configurada e passando (testes e build validados automaticamente), cobertura de testes considerada suficiente, commits seguindo Conventional Commits GitHub, documentação relevante escrita/atualizada, nenhum segredo ou lixo incluído no código, PR revisado com sucesso. A integração final só ocorre com quality gate 100% verde. Somente assim a entrega é confirmada e o código integrado oficialmente ao ecossistema Aurora.

## 6. Critérios de Rejeição

Mesmo seguindo todas as fases, algumas falhas típicas podem invalidar uma entrega (pull request) por não conformidade com este manual. Abaixo listamos critérios que resultarão em reprovação ou solicitação de correções antes do merge:

- Estrutura de código incorreta: Não utilizar o layout src/ (ex.: colocar código fonte fora de src/) ou posicionar o projeto no diretório errado (ex.: serviço em libs/ em vez de apps/). Qualquer desvio da estrutura padronizada será recusado.
- Definição de dependências incompleta: Falha em declarar dependências no pyproject.toml/Poetry – por exemplo, a aplicação tentar usar um pacote não listado (quebrando o ambiente limpo) ou esquecer de diferenciar dependência dev de prod. Importações quebradas devido a dependência ausente implicam rejeição imediata da entrega.
- Ausência ou falha de testes automatizados: Se o projeto não inclui testes mínimos ou se os testes não executam corretamente (todas as jobs de testes na CI devem passar). Entregas sem testes para novas funcionalidades serão barradas até que testes sejam adicionados.
- Cobertura de testes insuficiente: Quando a alteração não cobre cenários críticos ou reduz drasticamente a cobertura global sem justificativa. Por exemplo, entrega de um módulo complexo sem testes unitários correspondentes será questionada. Cada PR deve manter ou melhorar a confiabilidade – a cobertura é um indicativo disso GitHub.
- Falha no build Docker ou container não saudável: Entregas onde o Dockerfile está ausente, incorreto ou a imagem resultante não builda com sucesso serão rejeitadas. Da mesma forma, se o container não iniciar corretamente ou não expor um endpoint de saúde funcional, a entrega não atende ao protocolo Production-First. O build da imagem faz parte das verificações obrigatórias – build quebrado na CI = PR rejeitado.
- Não conformidade com CI/CD: Se a pipeline de CI apontar falhas (testes vermelhos, erro ao construir imagem, linters acusando problemas), a entrega não poderá ser integrada. É responsabilidade do autor corrigir todos os erros de CI antes de nova avaliação. PRs não devem ser mesclados com status checks falhando.
- Violação de padrão de commits: Mensagens de commit que não seguem Conventional Commits (por exemplo, mensagens genéricas tipo "fix bug" sem prefixo, ou vários commits "WIP") serão motivo de reprovação até serem corrigidas (via squash ou rebase interativo). Manter o histórico limpo e semântico é condição sine qua non do merge GitHub.
- Código fora do padrão de qualidade: Inclui não usar formatação padrão (código desformatado pelo Black), não corrigir warnings simples apontados pelo Ruff/flake8, ou ignorar convenções estabelecidas pelo projeto. O checklist de PR enfatiza a necessidade de código formatado e limpo GitHub – se os maintainers identificarem problemas de estilo que poderiam ser prevenidos, o PR pode ser rejeitado até ajuste.
- Inclusão de artefatos indesejados ou segredos: Qualquer arquivo desnecessário adicionado ao commit (ex.: ficheiros de cache, binaries temporários, credenciais, chaves privadas, dumps de DB) será motivo de reprovação imediata. Além de aumentar o ruído no repositório, pode implicar risco de segurança. Verifique sempre o git diff antes de commitar e remova tais artefatos. Nunca versione segredos de produção – use as ferramentas de gestão de segredos adequadas.
- Documentação desatualizada ou ausente: Se a entrega modifica a forma de uso do sistema (por exemplo, adiciona um novo serviço) e não traz a documentação correspondente (README ou manual de uso), os revisores podem solicitar ajustes. Uma das últimas caixas do checklist de PR é "Documentação foi atualizada (quando aplicável)" GitHub – leve isso a sério. Entregas que causam dúvidas ao utilizador final ou à equipe devido à falta de docs serão recusadas até esclarecimento.

Em suma, uma entrega será rejeitada caso não atenda plenamente aos requisitos normativos das Fases 1–4 deste manual. Cabe ao desenvolvedor, antes de pedir a integração, revisar sua própria entrega à luz destes critérios, garantindo que não caia em nenhum dos casos acima. Assim, evitamos retrabalho e aceleramos o ciclo de desenvolvimento com qualidade.

## 7. Glossário

- Monorepo Aurora (aurora-plataform): Repositório único que acomoda múltiplos projetos (serviços, libs) do ecossistema Aurora. Permite reutilização máxima de código e gestão unificada de versões, ao custo de demandar alta padronização interna.
- Production-First: Filosofia de desenvolvimento adotada pela Aurora onde cada componente é construído já com mentalidade de produção – incluindo testes, containerização e automação desde o início – em vez de primeiro “funcionar de qualquer jeito” e depois adaptar para produção. Objetiva eliminar surpresas na implantação e reduzir intervenções reativas tardias.
- Poetry: Ferramenta de gerenciamento de dependências e embalamento para projetos Python. Substitui pip/pipenv, usando o arquivo pyproject.toml para declarar metadados do projeto e dependências. Gera um lockfile para reproduzir instalações. No contexto Aurora, é obrigatório o uso do Poetry para gerenciar dependências e environment.
- pyproject.toml: Ficheiro de configuração que descreve um projeto Python (PEP 518). Nele o Poetry armazena informações do projeto (nome, versão, autores) e suas dependências (seção [tool.poetry.dependencies] e [tool.poetry.dev-dependencies] ou grupos). É a fonte de verdade para instalar libs requeridas.
- Dependência de Produção vs. Desenvolvimento: Dependências de produção (ou runtime) são aquelas necessárias para a aplicação funcionar em ambiente produtivo (p.ex., framework web, biblioteca de acesso a BD). Já dependências de desenvolvimento são úteis apenas durante o desenvolvimento e testes (p.ex., pytest, black, faker). No Poetry, separam-se essas categorias para que o deploy inclua apenas o necessário.
- Editable install (instalação editável): Modo de instalar um pacote Python de forma que alterações no código fonte reflitam imediatamente no ambiente (normalmente obtido via pip install -e . ou, no caso do Poetry, pelo fato de rodar poetry install no diretório do projeto). Isso permite desenvolver sem reinstalar manualmente a cada mudança.
- Teste unitário vs. de integração: Teste unitário verifica uma unidade individual de código (função, método) isoladamente, geralmente usando mocks para dependências externas. Teste de integração verifica o comportamento de múltiplos componentes do sistema em conjunto (por exemplo, chamar um endpoint da API e verificar interação com BD). Ambos são importantes: unitários garantem corretude interna e rapidez, integração garante que peças funcionam em conjunto conforme esperado.
- Coverage (Cobertura de testes): Métrica que indica porcentagem do código executada pelos testes. Cobertura alta sugere que vários caminhos foram testados, mas deve ser analisada qualitativamente (importa mais cobrir funcionalidades críticas do que perseguir um número cego). O projeto Aurora busca manter cobertura adequada para confiança nas entregas GitHub.
- Dockerfile: Script de construção de imagem Docker. Contém instruções para montar um ambiente contendo a aplicação e suas dependências. No contexto Aurora, cada serviço tem seu Dockerfile padronizado, incluindo steps de instalação via Poetry/pip e healthcheck.
- Imagem Docker: Resultado compilado do Dockerfile – um pacote imutável que contém o sistema operacional minimal + dependências + código do aplicativo pronto para execução. É o artefato implantável em produção ou em clusters.
- Healthcheck: Mecanismo de verificação de saúde de um container. Consiste em uma instrução no Dockerfile que define um comando a ser executado periodicamente dentro do container; o retorno desse comando (0 para sucesso, diferente de 0 para falha) indica se o container está saudável. Usualmente, aponta para um endpoint HTTP do próprio serviço (ex.: /health). Utilizado por orquestradores para reiniciar serviços travados ou sinalizar problemas.
- CI/CD (Continuous Integration/Continuous Deployment): Prática de integrar código continuamente através de automação. CI refere-se ao processo de construir e testar o código a cada alteração enviada (garantindo que a integração de múltiplos desenvolvedores não quebre nada). CD estende para implantar essas alterações automaticamente em ambientes (staging/produção) após passarem nos testes. No Aurora, a CI é implementada via GitHub Actions (workflows de build/test) e garante que só código válido seja mesclado GitHub.
- Conventional Commits: Padrão de formatação de mensagens de commit, onde cada commit começa com um tipo de mudança e possivelmente escopo, seguido de uma breve descrição. Ex.: feat: descrição do feature, fix(core): correção de bug no core. Este padrão facilita a geração de changelog e o entendimento das alterações. Tipos comuns incluem feat, fix, docs, style, refactor, perf, test, chore GitHub. Mensagens devem ser redigidas no imperativo presente ("adicionar X", não "adicionou X").
- Checklist de PR: Lista de verificação a ser cumprida antes de concluir um Pull Request. No Aurora, inclui itens de qualidade (formatação, testes, cobertura), documentação e conformidade com commits semânticos e ausência de segredos GitHub. É responsabilidade do autor marcar todos os itens como feitos, garantindo que o PR está pronto para revisão/merge.
- Segredo (credential secret): Informação sensível usada pela aplicação (tokens de API, senhas de BD, chaves privadas etc.) que não deve ser exposta publicamente no repositório. Deve ser carregada via variáveis de ambiente ou serviços de segredos. Versionar um segredo é considerado falha grave de segurança. Ferramentas automatizadas podem fazer scan do repositório para detectar segredos acidentalmente commitados. Desenvolvedores devem revisar diffs para evitar esse deslize e utilizar placeholders ou mecanismos seguros de configuração (como Dynaconf) GitHub.
- Fonte de Verdade: Conceito de um documento ou artefato que serve como referência definitiva. No contexto deste manual, significa que ele passa a ser o guia oficial para como construir software Aurora, superando instruções informais ou anteriores. Da mesma forma, o Códice Aurora é a fonte de verdade estratégica (doutrina) GitHub, enquanto este manual é operacional. Qualquer divergência deve ser atualizada aqui para virar nova fonte de verdade.
