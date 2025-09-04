#!/usr/bin/env python3
"""
DataJud Normalizer

Converts raw JSON data from DataJud API to normalized JSONL format
suitable for ingestion and processing.
"""

from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, Iterator, Union


def normalize_process_record(raw_process: Dict[str, Any]) -> Dict[str, Any]:
    """
    Normalize a single process record from DataJud API.
    
    Args:
        raw_process: Raw process data from API
        
    Returns:
        Normalized process record
    """
    # Extract basic information
    processo_numero = raw_process.get("numeroProcesso", "")
    orgao_julgador = raw_process.get("orgaoJulgador", {})
    classe = raw_process.get("classe", {})
    
    # Normalize dates
    data_autuacao = raw_process.get("dataAutuacao")
    data_ultima_atualizacao = raw_process.get("dataUltimaAtualizacao")
    
    # Extract parties
    partes = raw_process.get("partes", [])
    autores = [p.get("nome", "") for p in partes if p.get("polo") == "ativo"]
    reus = [p.get("nome", "") for p in partes if p.get("polo") == "passivo"]
    
    # Extract movements
    movimentos = raw_process.get("movimentos", [])
    ultimo_movimento = movimentos[0] if movimentos else {}
    
    # Build normalized record
    normalized = {
        "id": f"datajud_{processo_numero}",
        "numero_processo": processo_numero,
        "orgao_julgador": {
            "codigo": orgao_julgador.get("codigo", ""),
            "nome": orgao_julgador.get("nome", ""),
            "instancia": orgao_julgador.get("instancia", "")
        },
        "classe": {
            "codigo": classe.get("codigo", ""),
            "nome": classe.get("nome", "")
        },
        "assuntos": raw_process.get("assuntos", []),
        "partes": {
            "autores": autores,
            "reus": reus,
            "todas": [p.get("nome", "") for p in partes]
        },
        "data_autuacao": data_autuacao,
        "data_ultima_atualizacao": data_ultima_atualizacao,
        "ultimo_movimento": {
            "data": ultimo_movimento.get("dataMovimento"),
            "codigo": ultimo_movimento.get("codigoMovimento"),
            "nome": ultimo_movimento.get("nomeMovimento"),
            "texto": ultimo_movimento.get("textoMovimento", "")
        } if ultimo_movimento else {},
        "valor_da_causa": raw_process.get("valorDaCausa"),
        "segredo_justica": raw_process.get("segredoJustica", False),
        "fonte_dados": "datajud_api",
        "timestamp_normalizacao": datetime.now(timezone.utc).isoformat(),
        # Keep original data for reference
        "_raw": raw_process
    }
    
    return normalized


def normalize_text_content(normalized_record: Dict[str, Any]) -> str:
    """
    Extract and combine text content from normalized record for chunking.
    
    Args:
        normalized_record: Normalized process record
        
    Returns:
        Combined text content
    """
    parts = []
    
    # Add process number and basic info
    parts.append(f"Processo: {normalized_record.get('numero_processo', 'N/A')}")
    
    # Add court info
    orgao = normalized_record.get("orgao_julgador", {})
    if orgao.get("nome"):
        parts.append(f"Órgão Julgador: {orgao['nome']}")
    
    # Add class info
    classe = normalized_record.get("classe", {})
    if classe.get("nome"):
        parts.append(f"Classe: {classe['nome']}")
    
    # Add parties
    partes = normalized_record.get("partes", {})
    if partes.get("autores"):
        parts.append(f"Autores: {', '.join(partes['autores'])}")
    if partes.get("reus"):
        parts.append(f"Réus: {', '.join(partes['reus'])}")
    
    # Add subjects
    assuntos = normalized_record.get("assuntos", [])
    if assuntos:
        assunto_names = [a.get("nome", "") for a in assuntos if a.get("nome")]
        if assunto_names:
            parts.append(f"Assuntos: {', '.join(assunto_names)}")
    
    # Add last movement
    ultimo_mov = normalized_record.get("ultimo_movimento", {})
    if ultimo_mov.get("texto"):
        parts.append(f"Último Movimento: {ultimo_mov['texto']}")
    
    return "\n\n".join(parts)


def normalize_file(input_file: str, output_file: str) -> None:
    """
    Normalize a JSON file to JSONL format.
    
    Args:
        input_file: Path to input JSON file
        output_file: Path to output JSONL file
    """
    with open(input_file, "r", encoding="utf-8") as f:
        data = json.load(f)
    
    # Handle both single record and list of records
    if isinstance(data, dict):
        records = [data]
    elif isinstance(data, list):
        records = data
    else:
        raise ValueError("Input must be a JSON object or array")
    
    with open(output_file, "w", encoding="utf-8") as f:
        for raw_record in records:
            normalized = normalize_process_record(raw_record)
            f.write(json.dumps(normalized, ensure_ascii=False) + "\n")
    
    print(f"Normalized {len(records)} records to {output_file}")


def main():
    """CLI entry point for normalizer."""
    parser = argparse.ArgumentParser(description="DataJud Normalizer")
    parser.add_argument("input_file", help="Input JSON file")
    parser.add_argument("output_file", help="Output JSONL file")
    parser.add_argument("--verbose", "-v", action="store_true", help="Verbose output")
    
    args = parser.parse_args()
    
    try:
        normalize_file(args.input_file, args.output_file)
    except Exception as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()