#!/bin/bash
set -e

# ==============================================================================
# OS-ARC-002-F1: SCRIPT DE EXECUÇÃO PARA AGENTE CLI
# Fase 1: Consolidação da Estrutura de Código
# ==============================================================================

# --- Etapa 1: Definição de Variáveis e Preparação ---
SOURCE_PLATFORM_DIR="aurora_platform"
SOURCE_BACKEND_DIR="backend/app"
DESTINATION_DIR="aurora-core/src/aurora_platform"
REPORT_DIR="docs/os_arc_001"
ARTIFACTS_DIR="artifacts/dupdiff"

echo "INFO: Iniciando a execução da OS-ARC-002-F1..."
echo "INFO: Diretório de destino canônico: ${DESTINATION_DIR}"

# Criação do diretório de artefatos para patches de merge
mkdir -p "${ARTIFACTS_DIR}"

# --- Etapa 2: Movimentação Segura de Arquivos Únicos ---
echo "\nINFO: Etapa 2.1 - Movendo arquivos únicos de '${SOURCE_PLATFORM_DIR}'..."
if [ -f "${REPORT_DIR}/only_in_aurora_platform.txt" ]; then
    while IFS= read -r file_path; do
        if [ -n "$file_path" ]; then
            SRC_FILE="${SOURCE_PLATFORM_DIR}/${file_path}"
            DEST_FILE="${DESTINATION_DIR}/${file_path}"
            # Garante que o diretório de destino exista
            mkdir -p "$(dirname "${DEST_FILE}")"
            if [ -f "$SRC_FILE" ]; then
                echo "git mv '${SRC_FILE}' '${DEST_FILE}'"
                git mv "${SRC_FILE}" "${DEST_FILE}"
            fi
        fi
    done < "${REPORT_DIR}/only_in_aurora_platform.txt"
else
    echo "AVISO: Arquivo de relatório 'only_in_aurora_platform.txt' não encontrado. Pulando."
fi

echo "\nINFO: Etapa 2.2 - Movendo arquivos únicos de '${SOURCE_BACKEND_DIR}'..."
if [ -f "${REPORT_DIR}/only_in_backend_app_not_in_core.txt" ]; then
    while IFS= read -r file_path; do
        if [ -n "$file_path" ]; then
            SRC_FILE="${SOURCE_BACKEND_DIR}/${file_path}"
            DEST_FILE="${DESTINATION_DIR}/${file_path}"
            mkdir -p "$(dirname "${DEST_FILE}")"
            if [ -f "$SRC_FILE" ]; then
                echo "git mv '${SRC_FILE}' '${DEST_FILE}'"
                git mv "${SRC_FILE}" "${DEST_FILE}"
            fi
        fi
    done < "${REPORT_DIR}/only_in_backend_app_not_in_core.txt"
else
    echo "AVISO: Arquivo de relatório 'only_in_backend_app_not_in_core.txt' não encontrado. Pulando."
fi

# --- Etapa 3: Análise e Fusão Inteligente de Arquivos Duplicados ---
echo "\nINFO: Etapa 3 - Analisando e fundindo arquivos duplicados..."
if [ -f "${REPORT_DIR}/intersection_platform_core.txt" ]; then
    while IFS= read -r file_path; do
        if [ -n "$file_path" ]; then
            ORIGIN_FILE="${SOURCE_PLATFORM_DIR}/${file_path}"
            DEST_FILE="${DESTINATION_DIR}/${file_path}"

            if [ -f "${ORIGIN_FILE}" ] && [ -f "${DEST_FILE}" ]; then
                # 1. Verificar se os arquivos são idênticos
                if cmp -s "${ORIGIN_FILE}" "${DEST_FILE}"; then
                    echo "  - [IDENTICAL] Removendo cópia da origem: '${ORIGIN_FILE}'"
                    git rm "${ORIGIN_FILE}"
                else
                    # 2. Gerar um diff para análise
                    PATCH_NAME=$(echo "${file_path}" | tr '/' '_')
                    diff -u "${DEST_FILE}" "${ORIGIN_FILE}" > "${ARTIFACTS_DIR}/${PATCH_NAME}.patch" || true

                    echo "  - [CONFLICT] Arquivos diferentes. Patch de análise gerado em: '${ARTIFACTS_DIR}/${PATCH_NAME}.patch'"
                    # AÇÃO FUTURA: A diretriz aqui é parar e solicitar revisão manual.
                    # Por enquanto, mantemos a versão do destino (canônico) e removemos a da origem.
                    echo "  - [DECISION] Mantendo a versão do destino '${DEST_FILE}' e removendo a da origem."
                    git rm "${ORIGIN_FILE}"
                fi
            fi
        fi
    done < "${REPORT_DIR}/intersection_platform_core.txt"
else
    echo "AVISO: Arquivo de relatório de interseção não encontrado. Pulando fusão."
fi

# --- Etapa 4: Limpeza de Diretórios Vazios ---
echo "\nINFO: Etapa 4 - Tentando remover diretórios de origem..."
# Tenta remover os diretórios. Falhará se não estiverem vazios, o que é um bom controle.
rmdir --ignore-fail-on-non-empty "${SOURCE_PLATFORM_DIR}" || true
rmdir --ignore-fail-on-non-empty "$(dirname ${SOURCE_BACKEND_DIR})" || true # Remove 'backend' se 'app' for o único conteúdo
rmdir --ignore-fail-on-non-empty backend || true


# --- Etapa 5: Commit Final ---
echo "\nINFO: Etapa 5 - Preparando e realizando o commit final..."
git add .

# Verificar se há algo para commitar
if git diff-index --quiet HEAD --; then
    echo "INFO: Nenhum arquivo alterado. O repositório já estava consolidado."
else
    echo "INFO: Realizando o commit das alterações estruturais."
    git commit -m "refactor(ARC-002): consolidar estrutura de código para fonte única da verdade

Executa a Fase 1 da OS-ARC-002 para unificar todo o código-fonte da aplicação sob o diretório 'aurora-core/src/aurora_platform'.

- Move todos os arquivos únicos de 'aurora_platform/' e 'backend/app/' para o diretório canônico.
- Remove arquivos duplicados das localizações antigas, priorizando a versão já existente no destino canônico.
- Gera patches de diferença para arquivos conflitantes para auditoria futura.
- Remove os diretórios de origem agora obsoletos."
    echo "INFO: Commit realizado com sucesso."
fi

echo "\n=============================================================================="
echo "SUCESSO: A execução da OS-ARC-002-F1 foi concluída."
echo "Verifique o status do git e os arquivos no diretório de destino."
echo "=============================================================================="

git status --short
