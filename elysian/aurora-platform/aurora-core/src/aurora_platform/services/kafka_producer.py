"""Minimal stub for kafka_producer used by tests.

Provides `send_entity_upsert` which performs a no-op or logs payload; designed
so tests that import it can run without a running Kafka broker.
"""

from typing import Any, Dict


def send_entity_upsert(entity: Dict[str, Any]) -> None:
    """No-op stub that pretends to send an entity upsert to Kafka."""
    # In the real implementation this would serialize and publish to Kafka.
    # For unit tests we keep it a no-op to avoid external dependencies.
    return None
