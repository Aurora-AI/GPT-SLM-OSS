"""Minimal in-repo stub for adk_client used by tests.

This provides light-weight, in-memory behavior to satisfy unit tests
and avoid external dependencies during CI bootstrapping.
"""
from typing import Any, Dict, List

_memory_store: List[Dict[str, Any]] = []


def autosave_to_memory(conversation: List[Dict[str, Any]], scope: Dict[str, Any]) -> None:
    """Append conversation to in-memory store tagged by scope."""
    _memory_store.append({"scope": scope, "conversation": conversation})


def search_memory(query: str, scope: Dict[str, Any]) -> List[Dict[str, Any]]:
    """Return any entries whose conversation contains the query term (naive)."""
    results: List[Dict[str, Any]] = []
    for entry in _memory_store:
        if entry.get("scope") == scope:
            for msg in entry.get("conversation", []):
                if query.lower() in str(msg.get("content", "")).lower():
                    results.append(entry)
                    break
    return results
