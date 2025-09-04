"""
DataJud Connector Smoke Tests

Network-free tests for CI validation.
Tests help functionality and basic operations without making actual API calls.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest


# Path to the aurora-poc/datajud directory
DATAJUD_DIR = Path(__file__).parent.parent.parent / "aurora-poc" / "datajud"


def test_datajud_directory_exists():
    """Test that the DataJud POC directory exists."""
    assert DATAJUD_DIR.exists(), f"DataJud directory not found: {DATAJUD_DIR}"
    assert DATAJUD_DIR.is_dir(), f"DataJud path is not a directory: {DATAJUD_DIR}"


def test_required_files_exist():
    """Test that all required files are present."""
    required_files = [
        "datajud_connector_poc.py",
        "normalizer.py", 
        "chunker.py",
        "Makefile"
    ]
    
    for filename in required_files:
        filepath = DATAJUD_DIR / filename
        assert filepath.exists(), f"Required file missing: {filename}"


def test_connector_help_command():
    """Test that connector help command works without network."""
    script_path = DATAJUD_DIR / "datajud_connector_poc.py"
    
    result = subprocess.run(
        [sys.executable, str(script_path), "--help"],
        capture_output=True,
        text=True,
        cwd=str(DATAJUD_DIR)
    )
    
    assert result.returncode == 0, f"Help command failed: {result.stderr}"
    assert "DataJud Connector POC" in result.stdout
    assert "--query" in result.stdout


def test_normalizer_help_command():
    """Test that normalizer help command works."""
    script_path = DATAJUD_DIR / "normalizer.py"
    
    result = subprocess.run(
        [sys.executable, str(script_path), "--help"],
        capture_output=True,
        text=True,
        cwd=str(DATAJUD_DIR)
    )
    
    assert result.returncode == 0, f"Normalizer help failed: {result.stderr}"
    assert "DataJud Normalizer" in result.stdout
    assert "input_file" in result.stdout


def test_chunker_help_command():
    """Test that chunker help command works."""
    script_path = DATAJUD_DIR / "chunker.py"
    
    result = subprocess.run(
        [sys.executable, str(script_path), "--help"],
        capture_output=True,
        text=True,
        cwd=str(DATAJUD_DIR)
    )
    
    assert result.returncode == 0, f"Chunker help failed: {result.stderr}"
    assert "DataJud Chunker" in result.stdout
    assert "chunk-size" in result.stdout


def test_makefile_help_target():
    """Test that Makefile help target works."""
    result = subprocess.run(
        ["make", "datajud-help"],
        capture_output=True,
        text=True,
        cwd=str(DATAJUD_DIR)
    )
    
    assert result.returncode == 0, f"Make help failed: {result.stderr}"
    assert "DataJud R2 POC" in result.stdout
    assert "Available targets" in result.stdout


def test_makefile_test_help_target():
    """Test Makefile test-help target for smoke testing."""
    result = subprocess.run(
        ["make", "test-help"],
        capture_output=True,
        text=True,
        cwd=str(DATAJUD_DIR)
    )
    
    assert result.returncode == 0, f"Make test-help failed: {result.stderr}"
    assert "All help commands work" in result.stdout


def test_normalizer_basic_functionality():
    """Test normalizer with mock data (no network required)."""
    # Import the normalizer module
    sys.path.insert(0, str(DATAJUD_DIR))
    
    try:
        from normalizer import normalize_process_record, normalize_text_content
        
        # Mock DataJud process record
        mock_process = {
            "numeroProcesso": "1234567-89.2023.8.01.0001",
            "orgaoJulgador": {
                "codigo": "001",
                "nome": "Tribunal de Justiça de Test",
                "instancia": "1"
            },
            "classe": {
                "codigo": "318",
                "nome": "Ação Civil Pública"
            },
            "partes": [
                {"nome": "Ministério Público", "polo": "ativo"},
                {"nome": "Empresa XYZ", "polo": "passivo"}
            ],
            "assuntos": [
                {"codigo": "10334", "nome": "Direito Ambiental"}
            ],
            "movimentos": [
                {
                    "dataMovimento": "2023-12-01",
                    "codigoMovimento": "123",
                    "nomeMovimento": "Despacho",
                    "textoMovimento": "Determino a citação do réu"
                }
            ],
            "dataAutuacao": "2023-11-15",
            "valorDaCausa": 50000.0,
            "segredoJustica": False
        }
        
        # Test normalization
        normalized = normalize_process_record(mock_process)
        
        assert normalized["numero_processo"] == "1234567-89.2023.8.01.0001"
        assert normalized["orgao_julgador"]["nome"] == "Tribunal de Justiça de Test"
        assert normalized["partes"]["autores"] == ["Ministério Público"]
        assert normalized["partes"]["reus"] == ["Empresa XYZ"]
        assert normalized["fonte_dados"] == "datajud_api"
        assert "_raw" in normalized
        
        # Test text content extraction
        text_content = normalize_text_content(normalized)
        assert "Processo: 1234567-89.2023.8.01.0001" in text_content
        assert "Ministério Público" in text_content
        assert "Empresa XYZ" in text_content
        
    finally:
        sys.path.remove(str(DATAJUD_DIR))


def test_chunker_basic_functionality():
    """Test chunker with mock data (no network required)."""
    sys.path.insert(0, str(DATAJUD_DIR))
    
    try:
        from chunker import chunk_text, create_chunk_record
        
        # Test text chunking
        text = "Este é um texto longo que precisa ser dividido em pedaços menores. " * 20
        chunks = chunk_text(text, chunk_size=100, overlap=20)
        
        assert len(chunks) > 1
        assert all(len(chunk) <= 120 for chunk in chunks)  # Allow some flexibility
        
        # Test chunk record creation
        mock_source = {
            "id": "test_123",
            "numero_processo": "1234567-89.2023.8.01.0001",
            "orgao_julgador": {"nome": "Test Court"},
            "fonte_dados": "datajud_api"
        }
        
        chunk_record = create_chunk_record(
            chunk_text="Test chunk content",
            chunk_index=0,
            total_chunks=3,
            source_record=mock_source
        )
        
        assert chunk_record["id"] == "test_123_000"
        assert chunk_record["text"] == "Test chunk content"
        assert chunk_record["chunk_index"] == 0
        assert chunk_record["total_chunks"] == 3
        assert chunk_record["source_id"] == "test_123"
        
    finally:
        sys.path.remove(str(DATAJUD_DIR))


def test_connector_client_creation():
    """Test DataJud client creation without making requests."""
    sys.path.insert(0, str(DATAJUD_DIR))
    
    try:
        from datajud_connector_poc import DataJudClient
        
        client = DataJudClient(
            base_url="https://test.example.com",
            api_key="test-key"
        )
        
        assert client.base_url == "https://test.example.com"
        assert client.api_key == "test-key"
        
        # Test that client can be closed without errors
        client.close()
        
    finally:
        sys.path.remove(str(DATAJUD_DIR))


def test_end_to_end_with_mock_data():
    """Test complete flow with mock data (no network)."""
    with tempfile.TemporaryDirectory() as temp_dir:
        temp_path = Path(temp_dir)
        
        # Create mock raw JSON file
        mock_data = [
            {
                "numeroProcesso": "1111111-11.2023.8.01.0001",
                "orgaoJulgador": {"nome": "Court A"},
                "classe": {"nome": "Civil Action"},
                "partes": [{"nome": "Party A", "polo": "ativo"}],
                "assuntos": [{"nome": "Contract Law"}],
                "movimentos": [{"textoMovimento": "Initial filing"}],
                "dataAutuacao": "2023-01-01"
            }
        ]
        
        raw_file = temp_path / "raw.json"
        normalized_file = temp_path / "normalized.jsonl"
        chunks_file = temp_path / "chunks.jsonl"
        
        # Write mock raw data
        with open(raw_file, "w", encoding="utf-8") as f:
            json.dump(mock_data, f, ensure_ascii=False, indent=2)
        
        # Test normalization
        result = subprocess.run(
            [
                sys.executable,
                str(DATAJUD_DIR / "normalizer.py"),
                str(raw_file),
                str(normalized_file)
            ],
            capture_output=True,
            text=True,
            cwd=str(DATAJUD_DIR)
        )
        
        assert result.returncode == 0, f"Normalization failed: {result.stderr}"
        assert normalized_file.exists()
        
        # Verify normalized content
        with open(normalized_file, "r", encoding="utf-8") as f:
            normalized_line = f.readline().strip()
            normalized_record = json.loads(normalized_line)
            
        assert normalized_record["numero_processo"] == "1111111-11.2023.8.01.0001"
        assert "datajud_" in normalized_record["id"]
        
        # Test chunking
        result = subprocess.run(
            [
                sys.executable,
                str(DATAJUD_DIR / "chunker.py"),
                str(normalized_file),
                str(chunks_file),
                "--chunk-size", "200"
            ],
            capture_output=True,
            text=True,
            cwd=str(DATAJUD_DIR)
        )
        
        assert result.returncode == 0, f"Chunking failed: {result.stderr}"
        assert chunks_file.exists()
        
        # Verify chunks content
        with open(chunks_file, "r", encoding="utf-8") as f:
            chunk_lines = f.readlines()
        
        assert len(chunk_lines) >= 1
        
        first_chunk = json.loads(chunk_lines[0])
        assert "text" in first_chunk
        assert "metadata" in first_chunk
        assert first_chunk["source_type"] == "datajud_process"