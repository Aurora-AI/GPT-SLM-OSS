from __future__ import annotations

import os
from pathlib import Path
from typing import Any, Dict, List, Tuple

# reaproveita as classes do loader
# Usa import relativo para tornar o módulo autocontido
from .hrm_loader import RuleSet, load_rules

# Diretório base seguro para regras HRM
SECURE_HRM_BASE_DIR = Path("src/hrm").resolve()


def _matches(facts: Dict[str, Any], conditions: Dict[str, Any]) -> bool:
    """
    Casamento simples por igualdade rasa (chave -> valor).
    Futuras extensões: operadores (> < in regex), caminhos nested (a.b.c).
    """
    for k, v in (conditions or {}).items():
        if facts.get(k) != v:
            return False
    return True


def _explain(rule_id: str, conditions: Dict[str, Any]) -> Dict[str, Any]:
    return {
        "rule": rule_id,
        "why": "all 'when' conditions matched",
        "conditions": conditions or {},
    }


def _validate_rules_path(rules_path: str) -> str:
    """Valida caminho de regras para prevenir path traversal."""
    rules_path_obj = Path(rules_path).resolve()

    # Verifica se o caminho está dentro do diretório base seguro
    if not str(rules_path_obj).startswith(str(SECURE_HRM_BASE_DIR)):
        raise ValueError(
            f"Tentativa de path traversal detectada: {rules_path}")

    if not rules_path_obj.exists():
        raise FileNotFoundError(
            f"Arquivo de regras não encontrado: {rules_path}")

    return str(rules_path_obj)


def evaluate(
    facts: Dict[str, Any],
    rule_set_path: str | None = None,
) -> Dict[str, Any]:
    """
    Avalia um RuleSet YAML sobre 'facts' e retorna decisão + justificativas.
    - facts: dicionário de fatos de entrada.
    - rule_set_path: caminho do arquivo YAML; se None, usa HRM_DEFAULT_RULESET.
    """
    rules_path = rule_set_path or os.getenv(
        "HRM_DEFAULT_RULESET", "src/hrm/rules/sample_rules.yaml")

    # Validação segura do caminho
    try:
        validated_path = _validate_rules_path(rules_path)
    except (ValueError, FileNotFoundError):
        # Fallback seguro: tenta encontrar no diretório de regras padrão
        pkg_root = Path(__file__).parent
        alt_path = pkg_root / "rules" / Path(rules_path).name
        validated_path = _validate_rules_path(str(alt_path))

    rs: RuleSet = load_rules(validated_path)

    matched: List[Tuple[str, Dict[str, Any], Dict[str, Any]]] = []
    for r in rs.rules:
        if _matches(facts, r.when or {}):
            matched.append((r.id, r.when or {}, r.then or {}))

    # decisões: apenas agrega os 'then' das regras casadas; não resolve conflitos.
    # (Evolução: resolver conflitos por prioridade/precedência.)
    decisions: List[Dict[str, Any]] = []
    explanations: List[Dict[str, Any]] = []
    for rid, when, then in matched:
        decisions.append({"rule_id": rid, **then})
        explanations.append(_explain(rid, when))

    return {
        "status": "ok",
        "domain": rs.domain,
        "matched_rules": [rid for rid, _, _ in matched],
        "decisions": decisions,
        "explanation": explanations,
        "facts_echo": facts,
        "ruleset_version": rs.version,
        "ruleset_path": rules_path,
    }
