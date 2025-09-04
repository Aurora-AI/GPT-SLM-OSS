#!/usr/bin/env python3
"""
DataJud Connector POC - R2

Simple proof-of-concept for DataJud API integration with pagination,
normalization to JSONL, and chunking for RAG.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from typing import Any, Dict, List, Optional, Iterator
import httpx


class DataJudClient:
    """Simple DataJud API client with pagination support."""
    
    def __init__(self, base_url: Optional[str] = None, api_key: Optional[str] = None):
        self.base_url = base_url or os.getenv("DATAJUD_BASE_URL", "https://api.datajud.cnj.jus.br")
        self.api_key = api_key or os.getenv("DATAJUD_API_KEY", "")
        self._client: Optional[httpx.Client] = None
    
    def _get_client(self) -> httpx.Client:
        """Get or create HTTP client."""
        if self._client is None:
            headers = {}
            if self.api_key:
                headers["Authorization"] = f"Bearer {self.api_key}"
            
            self._client = httpx.Client(
                base_url=self.base_url,
                headers=headers,
                timeout=30.0
            )
        return self._client
    
    def close(self) -> None:
        """Close the HTTP client."""
        if self._client:
            self._client.close()
            self._client = None
    
    def query_processes(
        self, 
        query: str,
        page: int = 1,
        page_size: int = 100,
        **params
    ) -> Dict[str, Any]:
        """
        Query processes from DataJud API.
        
        Args:
            query: Search query string
            page: Page number (1-based)
            page_size: Items per page
            **params: Additional query parameters
            
        Returns:
            API response with processes data
        """
        client = self._get_client()
        
        query_params = {
            "q": query,
            "page": page,
            "size": page_size,
            **params
        }
        
        response = client.get("/api/processos", params=query_params)
        response.raise_for_status()
        return response.json()
    
    def iter_processes(
        self,
        query: str,
        page_size: int = 100,
        max_pages: Optional[int] = None,
        **params
    ) -> Iterator[Dict[str, Any]]:
        """
        Iterate over all processes matching the query.
        
        Args:
            query: Search query string
            page_size: Items per page
            max_pages: Maximum pages to fetch (None for all)
            **params: Additional query parameters
            
        Yields:
            Individual process records
        """
        page = 1
        
        while True:
            if max_pages and page > max_pages:
                break
                
            data = self.query_processes(
                query=query,
                page=page,
                page_size=page_size,
                **params
            )
            
            items = data.get("items", [])
            if not items:
                break
                
            for item in items:
                yield item
            
            # Check if there are more pages
            total_pages = data.get("totalPages", 1)
            if page >= total_pages:
                break
                
            page += 1


def main():
    """CLI entry point for DataJud connector POC."""
    parser = argparse.ArgumentParser(description="DataJud Connector POC - R2")
    parser.add_argument("--query", required=True, help="Search query")
    parser.add_argument("--page-size", type=int, default=100, help="Items per page")
    parser.add_argument("--max-pages", type=int, help="Maximum pages to fetch")
    parser.add_argument("--output", help="Output file (default: stdout)")
    parser.add_argument("--format", choices=["json", "jsonl"], default="json", help="Output format")
    
    args = parser.parse_args()
    
    client = DataJudClient()
    
    try:
        processes = list(client.iter_processes(
            query=args.query,
            page_size=args.page_size,
            max_pages=args.max_pages
        ))
        
        if args.format == "jsonl":
            output_lines = [json.dumps(proc, ensure_ascii=False) for proc in processes]
            output_content = "\n".join(output_lines)
        else:
            output_content = json.dumps(processes, ensure_ascii=False, indent=2)
        
        if args.output:
            with open(args.output, "w", encoding="utf-8") as f:
                f.write(output_content)
            print(f"Wrote {len(processes)} processes to {args.output}")
        else:
            print(output_content)
            
    except Exception as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)
    finally:
        client.close()


if __name__ == "__main__":
    main()