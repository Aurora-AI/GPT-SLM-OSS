"""
DataJud Integration Tests

Real API integration tests that require network access.
These tests are skipped by default and only run when explicitly enabled.

To run these tests:
1. Set environment variables: NO_NET=0 ALLOW_NET=1
2. Configure DataJud API credentials
3. Run: pytest tests/datajud/test_integration_real.py -v
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

import pytest


# Skip all tests in this module by default (require network)
pytestmark = pytest.mark.skipif(
    os.getenv("NO_NET", "1") == "1" or os.getenv("ALLOW_NET", "0") == "0",
    reason="Network tests disabled. Set NO_NET=0 ALLOW_NET=1 to enable."
)


# Path to the aurora-poc/datajud directory
DATAJUD_DIR = Path(__file__).parent.parent.parent / "aurora-poc" / "datajud"


@pytest.fixture
def datajud_credentials():
    """Fixture to check for required credentials."""
    base_url = os.getenv("DATAJUD_BASE_URL")
    api_key = os.getenv("DATAJUD_API_KEY")
    
    if not base_url and not api_key:
        pytest.skip("DataJud credentials not configured. Set DATAJUD_BASE_URL and/or DATAJUD_API_KEY")
    
    return {"base_url": base_url, "api_key": api_key}


def test_real_api_connection(datajud_credentials):
    """Test actual connection to DataJud API."""
    sys.path.insert(0, str(DATAJUD_DIR))
    
    try:
        from datajud_connector_poc import DataJudClient
        
        client = DataJudClient(
            base_url=datajud_credentials["base_url"],
            api_key=datajud_credentials["api_key"]
        )
        
        try:
            # Try a simple query with minimal results
            result = client.query_processes(
                query="test",
                page=1,
                page_size=1
            )
            
            # Verify response structure (DataJud API specific)
            assert isinstance(result, dict)
            # Add specific assertions based on actual DataJud API structure
            
        finally:
            client.close()
            
    finally:
        sys.path.remove(str(DATAJUD_DIR))


def test_real_pagination(datajud_credentials):
    """Test pagination with real API."""
    sys.path.insert(0, str(DATAJUD_DIR))
    
    try:
        from datajud_connector_poc import DataJudClient
        
        client = DataJudClient(
            base_url=datajud_credentials["base_url"],
            api_key=datajud_credentials["api_key"]
        )
        
        try:
            # Test iteration with small limits
            processes = list(client.iter_processes(
                query="direito",
                page_size=5,
                max_pages=2
            ))
            
            # Should get some results (or empty if no matches)
            assert isinstance(processes, list)
            
            if processes:
                # Verify structure of actual records
                first_process = processes[0]
                assert isinstance(first_process, dict)
                # Add assertions for expected fields based on real API
                
        finally:
            client.close()
            
    finally:
        sys.path.remove(str(DATAJUD_DIR))


def test_end_to_end_with_real_data(datajud_credentials):
    """Test complete pipeline with real API data."""
    with tempfile.TemporaryDirectory() as temp_dir:
        temp_path = Path(temp_dir)
        
        raw_file = temp_path / "real_raw.json"
        normalized_file = temp_path / "real_normalized.jsonl"
        chunks_file = temp_path / "real_chunks.jsonl"
        
        # Step 1: Query real API
        result = subprocess.run([
            sys.executable,
            str(DATAJUD_DIR / "datajud_connector_poc.py"),
            "--query", "tribunal",
            "--page-size", "3",
            "--max-pages", "1",
            "--output", str(raw_file),
            "--format", "json"
        ], 
        capture_output=True, 
        text=True,
        env={
            **os.environ,
            "DATAJUD_BASE_URL": datajud_credentials["base_url"] or "",
            "DATAJUD_API_KEY": datajud_credentials["api_key"] or ""
        },
        cwd=str(DATAJUD_DIR))
        
        if result.returncode != 0:
            pytest.fail(f"Real API query failed: {result.stderr}")
        
        assert raw_file.exists()
        
        # Verify we got valid JSON
        with open(raw_file, "r", encoding="utf-8") as f:
            raw_data = json.load(f)
        
        assert isinstance(raw_data, list)
        
        if not raw_data:
            pytest.skip("No data returned from API")
        
        # Step 2: Normalize
        result = subprocess.run([
            sys.executable,
            str(DATAJUD_DIR / "normalizer.py"),
            str(raw_file),
            str(normalized_file)
        ], capture_output=True, text=True, cwd=str(DATAJUD_DIR))
        
        assert result.returncode == 0, f"Normalization failed: {result.stderr}"
        assert normalized_file.exists()
        
        # Step 3: Chunk
        result = subprocess.run([
            sys.executable,
            str(DATAJUD_DIR / "chunker.py"),
            str(normalized_file),
            str(chunks_file),
            "--chunk-size", "400"
        ], capture_output=True, text=True, cwd=str(DATAJUD_DIR))
        
        assert result.returncode == 0, f"Chunking failed: {result.stderr}"
        assert chunks_file.exists()
        
        # Verify final output
        with open(chunks_file, "r", encoding="utf-8") as f:
            chunk_lines = f.readlines()
        
        assert len(chunk_lines) > 0
        
        # Verify chunk structure
        for line in chunk_lines[:3]:  # Check first few chunks
            chunk = json.loads(line)
            assert "text" in chunk
            assert "metadata" in chunk
            assert "source_id" in chunk
            assert chunk["source_type"] == "datajud_process"


def test_makefile_integration_flow(datajud_credentials):
    """Test complete Makefile flow with real API."""
    with tempfile.TemporaryDirectory() as temp_dir:
        # Run in temporary directory to avoid conflicts
        result = subprocess.run([
            "make", "all",
            "QUERY=test",
            "MAX_PAGES=1", 
            "PAGE_SIZE=2",
            f"OUTPUT_DIR={temp_dir}/artifacts"
        ],
        capture_output=True,
        text=True,
        env={
            **os.environ,
            "DATAJUD_BASE_URL": datajud_credentials["base_url"] or "",
            "DATAJUD_API_KEY": datajud_credentials["api_key"] or ""
        },
        cwd=str(DATAJUD_DIR))
        
        if result.returncode != 0:
            pytest.fail(f"Make all failed: {result.stderr}")
        
        # Verify output files were created
        artifacts_dir = Path(temp_dir) / "artifacts"
        assert (artifacts_dir / "datajud_raw.json").exists()
        assert (artifacts_dir / "datajud_normalized.jsonl").exists()
        assert (artifacts_dir / "datajud_chunks.jsonl").exists()


@pytest.mark.slow
def test_larger_dataset(datajud_credentials):
    """Test with larger dataset (marked as slow test)."""
    sys.path.insert(0, str(DATAJUD_DIR))
    
    try:
        from datajud_connector_poc import DataJudClient
        
        client = DataJudClient(
            base_url=datajud_credentials["base_url"],
            api_key=datajud_credentials["api_key"]
        )
        
        try:
            # Test with more data
            processes = list(client.iter_processes(
                query="direito civil",
                page_size=50,
                max_pages=3
            ))
            
            # Basic validation
            assert isinstance(processes, list)
            
            if processes:
                assert len(processes) <= 150  # 50 * 3 pages max
                
                # Test that all records have consistent structure
                for process in processes:
                    assert isinstance(process, dict)
                    # Add validation for required fields
                
        finally:
            client.close()
            
    finally:
        sys.path.remove(str(DATAJUD_DIR))


def test_error_handling_with_real_api(datajud_credentials):
    """Test error handling with real API."""
    sys.path.insert(0, str(DATAJUD_DIR))
    
    try:
        from datajud_connector_poc import DataJudClient
        
        # Test with invalid credentials/endpoint
        client = DataJudClient(
            base_url="https://invalid.example.com",
            api_key="invalid-key"
        )
        
        try:
            with pytest.raises(Exception):
                list(client.iter_processes(query="test", max_pages=1))
        finally:
            client.close()
            
    finally:
        sys.path.remove(str(DATAJUD_DIR))


if __name__ == "__main__":
    # Allow running this file directly for testing
    pytest.main([__file__, "-v"])