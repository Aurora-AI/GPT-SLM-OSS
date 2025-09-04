# DataJud R2 POC Makefile
# Pipeline padronizada (query → normalize → chunk) + alvos de amostra/probe.
# Compatível com scripts em aurora-poc/datajud/ ou na raiz do projeto.

.PHONY: help datajud-help query paginate normalize chunk all clean \
        test-help validate-scripts \
        datajud-query-sample dsl-file datajud-paginate-sample \
        datajud-normalize datajud-chunk datajud-all \
        datajud-probe-trt9 datajud-probe-trf1
.DEFAULT_GOAL := help

# ===== Configuração =====
PY           ?= python3
OUTPUT_DIR   ?= artifacts

# Query genérica
QUERY        ?= "tribunal de justica"
PAGE_SIZE    ?= 100
MAX_PAGES    ?= 2

# Chunking (RAG)
MAX_CHARS    ?= 1200   # alias ao CHUNK_SIZE antigo
OVERLAP      ?= 120

# ===== Paths de saída =====
RAW_JSON          := $(OUTPUT_DIR)/datajud_raw.json
NORMALIZED_JSONL  := $(OUTPUT_DIR)/datajud_normalized.jsonl
CHUNKS_JSONL      := $(OUTPUT_DIR)/datajud_chunks.jsonl

# ===== Local dos scripts =====
DATAJUD_DIR ?= aurora-poc/datajud
CONNECTOR   := $(DATAJUD_DIR)/datajud_connector_poc.py
NORMALIZER  := $(DATAJUD_DIR)/normalizer.py
CHUNKER     := $(DATAJUD_DIR)/chunker.py

# Helpers: escolhe script em aurora-poc/datajud/ ou fallback na raiz
define RUN_CONNECTOR
@if [ -f "$(CONNECTOR)" ]; then CMD="$(PY) $(CONNECTOR)"; else CMD="$(PY) datajud_connector_poc.py"; fi; $$CMD $(1)
endef

define RUN_NORMALIZER
@if [ -f "$(NORMALIZER)" ]; then \
  $(PY) $(NORMALIZER) --input "$(1)" --output "$(2)" || $(PY) $(NORMALIZER) "$(1)" "$(2)"; \
else \
  $(PY) normalizer.py --input "$(1)" --output "$(2)" || $(PY) normalizer.py "$(1)" "$(2)"; \
fi
endef

define RUN_CHUNKER
@if [ -f "$(CHUNKER)" ]; then \
  $(PY) $(CHUNKER) --input "$(1)" --output "$(2)" --max-chars $(MAX_CHARS) --overlap $(OVERLAP) \
  || $(PY) $(CHUNKER) "$(1)" "$(2)" --chunk-size $(MAX_CHARS) --overlap $(OVERLAP); \
else \
  $(PY) chunker.py --input "$(1)" --output "$(2)" --max-chars $(MAX_CHARS) --overlap $(OVERLAP) \
  || $(PY) chunker.py "$(1)" "$(2)" --chunk-size $(MAX_CHARS) --overlap $(OVERLAP); \
fi
endef

# ===== Help =====
help: datajud-help  ## Show this help message

datajud-help:  ## Show DataJud POC help
	@echo "DataJud POC — Automação, Normalização e Chunking"
	@echo ""
	@echo "Alvos gerais:"
	@echo "  help, datajud-help         - Mostrar esta ajuda"
	@echo "  query                      - Consultar DataJud (genérico) e salvar JSON bruto"
	@echo "  paginate                   - Alias para 'query' (com paginação)"
	@echo "  normalize                  - Normaliza JSON bruto -> JSONL"
	@echo "  chunk                      - Cria chunks (JSONL) para RAG"
	@echo "  all                        - Pipeline completa: query → normalize → chunk"
	@echo "  clean                      - Remover artefatos"
	@echo ""
	@echo "Config (sobrescrevível):"
	@echo "  QUERY='$(QUERY)'           - Busca"
	@echo "  PAGE_SIZE=$(PAGE_SIZE)                 - Itens por página"
	@echo "  MAX_PAGES=$(MAX_PAGES)                 - Máximo de páginas"
	@echo "  MAX_CHARS=$(MAX_CHARS)                 - Tamanho alvo do chunk"
	@echo "  OVERLAP=$(OVERLAP)                    - Sobreposição"
	@echo "  OUTPUT_DIR=$(OUTPUT_DIR)            - Diretório de saída"
	@echo ""
	@echo "Ambiente:"
	@echo "  DATAJUD_BASE_URL, DATAJUD_API_KEY"
	@echo ""
	@echo "Alvos de amostra/probe:"
	@echo "  datajud-query-sample       - TRF1 por numeroProcesso"
	@echo "  datajud-paginate-sample    - TJDFT via DSL"
	@echo "  datajud-normalize          - Normaliza samples (se existirem)"
	@echo "  datajud-chunk              - Chunk nos normalizados (se existirem)"
	@echo "  datajud-all                - Executa toda a sequência de amostras"
	@echo "  datajud-probe-trt9/trf1    - Probes rápidos"

# ===== Pipeline genérica =====
query: $(RAW_JSON)  ## Query DataJud API and save raw JSON

paginate: query     ## Alias para query (com paginação)

$(RAW_JSON): | $(OUTPUT_DIR)
	@echo "→ Querying DataJud API..."
	@$(call RUN_CONNECTOR,--query "$(QUERY)" --page-size $(PAGE_SIZE) --max-pages $(MAX_PAGES) --output "$@" --format json)
	@echo "✓ Raw data: $@"

normalize: $(NORMALIZED_JSONL)  ## Convert raw JSON to normalized JSONL

$(NORMALIZED_JSONL): $(RAW_JSON)
	@echo "→ Normalizing raw JSON to JSONL..."
	@$(call RUN_NORMALIZER,$<,$@)
	@echo "✓ Normalized: $@"

chunk: $(CHUNKS_JSONL)  ## Convert normalized JSONL to chunks

$(CHUNKS_JSONL): $(NORMALIZED_JSONL)
	@echo "→ Creating chunks from normalized data..."
	@$(call RUN_CHUNKER,$<,$@)
	@echo "✓ Chunks: $@"

all: $(CHUNKS_JSONL)  ## Run complete pipeline: query → normalize → chunk
	@echo "✓ Complete DataJud pipeline finished!"
	@echo "Arquivos gerados:"
	@echo "  Raw JSON:      $(RAW_JSON)"
	@echo "  Normalized:    $(NORMALIZED_JSONL)"
	@echo "  Chunks:        $(CHUNKS_JSONL)"
	@ls -la $(OUTPUT_DIR)

$(OUTPUT_DIR):
	@mkdir -p $(OUTPUT_DIR)

clean:  ## Clean generated artifacts
	@echo "→ Cleaning artifacts..."
	@rm -rf $(OUTPUT_DIR)
	@echo "✓ Cleaned: $(OUTPUT_DIR)"

# ===== Desenvolvimento =====
test-help:  ## Test help (smoke)
	@$(call RUN_CONNECTOR,--help) >/dev/null
	@$(PY) - <<'PY' >/dev/null || true
import sys
# smoke do normalizer/chunker --help se existirem
import os
for p in ("$(NORMALIZER)", "normalizer.py", "$(CHUNKER)", "chunker.py"):
    if os.path.isfile(p):
        os.system("$(PY) "+p+" --help >/dev/null 2>&1")
PY
	@echo "✓ Help commands OK"

validate-scripts:  ## Validate Python scripts syntax (se presentes)
	@for p in "$(CONNECTOR)" "datajud_connector_poc.py" "$(NORMALIZER)" "normalizer.py" "$(CHUNKER)" "chunker.py"; do \
	  [ -f "$$p" ] && $(PY) -m py_compile "$$p"; \
	done
	@echo "✓ Scripts compile successfully (present ones)"

# ===== Alvos de amostra/probe (conservados do main) =====
datajud-help-sample:
	@$(call RUN_CONNECTOR,--help)

datajud-query-sample:
	@$(call RUN_CONNECTOR,--tribunal api_publica_trf1 --numero 00008323520184013202 --size 10 --save $(OUTPUT_DIR)/trf1_00008323520184013202.json)

# Cria DSL de exemplo (TJDFT) se não existir
dsl-file:
	@if [ ! -f dsl_tjdft_exec_fiscal.json ]; then \
	  echo '{ "size": 100, "query": {"bool":{"must":[{"match":{"classe.codigo":1116}},{"match":{"orgaoJulgador.codigo":13597}}]}}, "sort":[{"@timestamp":{"order":"asc"}}] }' > dsl_tjdft_exec_fiscal.json; \
	  echo "[OK] dsl_tjdft_exec_fiscal.json criado."; \
	fi

datajud-paginate-sample: dsl-file
	@$(call RUN_CONNECTOR,--tribunal api_publica_tjdft --dsl-file dsl_tjdft_exec_fiscal.json --pages 2 --save $(OUTPUT_DIR)/tjdft_exec_fiscal_p1p2.json)

datajud-normalize:
	@$(call RUN_NORMALIZER,$(OUTPUT_DIR)/trf1_00008323520184013202.json,$(OUTPUT_DIR)/normalized_trf1_00008323520184013202.jsonl)
	@if [ -f $(OUTPUT_DIR)/tjdft_exec_fiscal_p1p2.json ]; then \
	  $(call RUN_NORMALIZER,$(OUTPUT_DIR)/tjdft_exec_fiscal_p1p2.json,$(OUTPUT_DIR)/normalized_tjdft_exec_fiscal.jsonl); \
	fi

datajud-chunk:
	@$(call RUN_CHUNKER,$(OUTPUT_DIR)/normalized_trf1_00008323520184013202.jsonl,$(OUTPUT_DIR)/chunks_trf1_00008323520184013202.jsonl)
	@if [ -f $(OUTPUT_DIR)/normalized_tjdft_exec_fiscal.jsonl ]; then \
	  $(call RUN_CHUNKER,$(OUTPUT_DIR)/normalized_tjdft_exec_fiscal.jsonl,$(OUTPUT_DIR)/chunks_tjdft_exec_fiscal.jsonl); \
	fi

datajud-all: datajud-query-sample datajud-paginate-sample datajud-normalize datajud-chunk

datajud-probe-trt9:
	@$(call RUN_CONNECTOR,--tribunal api_publica_trt9 --numero 0000993-58.2022.5.09.0014 --size 1 --save $(OUTPUT_DIR)/trt9_0000993-58.2022.5.09.0014.json --no-stdout)
	@head -n 40 $(OUTPUT_DIR)/trt9_0000993-58.2022.5.09.0014.json

datajud-probe-trf1:
	@$(call RUN_CONNECTOR,--tribunal api_publica_trf1 --numero 00008323520184013202 --size 1 --save $(OUTPUT_DIR)/trf1_probe.json --no-stdout)
	@head -n 40 $(OUTPUT_DIR)/trf1_probe.json
