#!/usr/bin/env python3
"""
DataJud Chunker

Converts normalized JSONL data to chunks suitable for RAG (Retrieval Augmented Generation).
Uses similar chunking strategies as the existing Aurora crawler.
"""

from __future__ import annotations

import argparse
import json
import sys
from typing import Any, Dict, List, Optional
from datetime import datetime, timezone
from pathlib import Path


def chunk_text(
    text: str, 
    chunk_size: int = 800, 
    overlap: int = 100,
    separators: Optional[List[str]] = None
) -> List[str]:
    """
    Split text into chunks with overlap.
    
    Args:
        text: Text to chunk
        chunk_size: Target chunk size in characters
        overlap: Overlap between chunks
        separators: List of separators to try (in order of preference)
        
    Returns:
        List of text chunks
    """
    if not text.strip():
        return []
    
    if separators is None:
        separators = ["\n\n", "\n", ". ", " "]
    
    # Try to use langchain splitter if available
    try:
        from langchain.text_splitter import RecursiveCharacterTextSplitter
        
        splitter = RecursiveCharacterTextSplitter(
            chunk_size=chunk_size,
            chunk_overlap=overlap,
            separators=separators,
            length_function=len,
        )
        return splitter.split_text(text)
        
    except ImportError:
        # Fallback to simple splitter
        return _simple_chunk_text(text, chunk_size, overlap)


def _simple_chunk_text(text: str, chunk_size: int, overlap: int) -> List[str]:
    """Simple text chunking fallback when langchain is not available."""
    if len(text) <= chunk_size:
        return [text]
    
    chunks = []
    start = 0
    
    while start < len(text):
        end = start + chunk_size
        
        if end >= len(text):
            # Last chunk
            chunk = text[start:]
        else:
            # Try to break at word boundary
            break_point = end
            for i in range(end, max(start + chunk_size // 2, 0), -1):
                if text[i] in [' ', '\n', '.', '!', '?']:
                    break_point = i + 1
                    break
            
            chunk = text[start:break_point]
        
        if chunk.strip():
            chunks.append(chunk.strip())
        
        # Move start position with overlap
        start = end - overlap
        if start <= 0:
            start = end
    
    return chunks


def create_chunk_record(
    chunk_text: str,
    chunk_index: int,
    total_chunks: int,
    source_record: Dict[str, Any],
    chunk_size: int = 800
) -> Dict[str, Any]:
    """
    Create a chunk record with metadata.
    
    Args:
        chunk_text: The chunked text content
        chunk_index: Index of this chunk (0-based)
        total_chunks: Total number of chunks from source
        source_record: Original normalized record
        chunk_size: Target chunk size used
        
    Returns:
        Chunk record with metadata
    """
    chunk_id = f"{source_record.get('id', 'unknown')}_{chunk_index:03d}"
    
    return {
        "id": chunk_id,
        "text": chunk_text,
        "chunk_index": chunk_index,
        "total_chunks": total_chunks,
        "chunk_size_target": chunk_size,
        "chunk_size_actual": len(chunk_text),
        "source_id": source_record.get("id"),
        "source_type": "datajud_process",
        "metadata": {
            "numero_processo": source_record.get("numero_processo"),
            "orgao_julgador": source_record.get("orgao_julgador", {}),
            "classe": source_record.get("classe", {}),
            "data_autuacao": source_record.get("data_autuacao"),
            "partes_principais": {
                "autores": source_record.get("partes", {}).get("autores", [])[:3],  # Limit for metadata
                "reus": source_record.get("partes", {}).get("reus", [])[:3]
            },
            "assuntos_principais": [
                a.get("nome", "") for a in source_record.get("assuntos", [])[:5]
            ],
            "segredo_justica": source_record.get("segredo_justica", False)
        },
        "timestamp_chunk": datetime.now(timezone.utc).isoformat(),
        "fonte_dados": source_record.get("fonte_dados", "datajud_api")
    }


def chunk_normalized_record(
    normalized_record: Dict[str, Any],
    chunk_size: int = 800,
    overlap: int = 100
) -> List[Dict[str, Any]]:
    """
    Convert a normalized process record into chunks.
    
    Args:
        normalized_record: Normalized process record
        chunk_size: Target chunk size
        overlap: Overlap between chunks
        
    Returns:
        List of chunk records
    """
    # Import normalize_text_content function
    import importlib.util
    import sys
    
    # Get normalizer module path
    current_dir = Path(__file__).parent
    normalizer_path = current_dir / "normalizer.py"
    
    # Import normalizer module
    spec = importlib.util.spec_from_file_location("normalizer", normalizer_path)
    normalizer_module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(normalizer_module)
    
    normalize_text_content = normalizer_module.normalize_text_content
    
    # Extract text content for chunking
    text_content = normalize_text_content(normalized_record)
    
    if not text_content.strip():
        return []
    
    # Split into chunks
    text_chunks = chunk_text(text_content, chunk_size, overlap)
    
    # Create chunk records
    chunk_records = []
    total_chunks = len(text_chunks)
    
    for i, chunk_text_content in enumerate(text_chunks):
        chunk_record = create_chunk_record(
            chunk_text=chunk_text_content,
            chunk_index=i,
            total_chunks=total_chunks,
            source_record=normalized_record,
            chunk_size=chunk_size
        )
        chunk_records.append(chunk_record)
    
    return chunk_records


def chunk_jsonl_file(
    input_file: str,
    output_file: str,
    chunk_size: int = 800,
    overlap: int = 100
) -> None:
    """
    Process a JSONL file of normalized records and create chunks.
    
    Args:
        input_file: Input JSONL file with normalized records
        output_file: Output JSONL file with chunks
        chunk_size: Target chunk size
        overlap: Overlap between chunks
    """
    total_records = 0
    total_chunks = 0
    
    with open(input_file, "r", encoding="utf-8") as infile, \
         open(output_file, "w", encoding="utf-8") as outfile:
        
        for line in infile:
            line = line.strip()
            if not line:
                continue
            
            try:
                normalized_record = json.loads(line)
                chunks = chunk_normalized_record(
                    normalized_record,
                    chunk_size=chunk_size,
                    overlap=overlap
                )
                
                for chunk in chunks:
                    outfile.write(json.dumps(chunk, ensure_ascii=False) + "\n")
                    total_chunks += 1
                
                total_records += 1
                
            except json.JSONDecodeError as e:
                print(f"Warning: Skipping invalid JSON line: {e}", file=sys.stderr)
                continue
            except Exception as e:
                print(f"Warning: Error processing record: {e}", file=sys.stderr)
                import traceback
                traceback.print_exc()
                continue
    
    print(f"Processed {total_records} records → {total_chunks} chunks in {output_file}")


def main():
    """CLI entry point for chunker."""
    parser = argparse.ArgumentParser(description="DataJud Chunker")
    parser.add_argument("input_file", help="Input JSONL file (normalized)")
    parser.add_argument("output_file", help="Output JSONL file (chunks)")
    parser.add_argument("--chunk-size", type=int, default=800, help="Target chunk size")
    parser.add_argument("--overlap", type=int, default=100, help="Overlap between chunks")
    parser.add_argument("--verbose", "-v", action="store_true", help="Verbose output")
    
    args = parser.parse_args()
    
    try:
        chunk_jsonl_file(
            input_file=args.input_file,
            output_file=args.output_file,
            chunk_size=args.chunk_size,
            overlap=args.overlap
        )
    except Exception as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()