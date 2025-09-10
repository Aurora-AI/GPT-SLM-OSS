import argparse
from pathlib import Path
from typing import List, Optional

import yaml
from pydantic import BaseModel, Field, ValidationError

# Diretório base seguro para regras HRM
SECURE_HRM_BASE_DIR = Path("src/hrm").resolve()


class Rule(BaseModel):
    id: str
    description: str
    when: dict
    then: dict


class RuleSet(BaseModel):
    version: int
    domain: str
    description: Optional[str] = None
    rules: List[Rule] = Field(default_factory=list)


def _validate_rules_path(path: str) -> str:
    """Valida caminho de arquivo de regras para prevenir path traversal."""
    path_obj = Path(path).resolve()
    
    # Verifica se o caminho está dentro do diretório base seguro
    if not str(path_obj).startswith(str(SECURE_HRM_BASE_DIR)):
        raise ValueError(f"Tentativa de path traversal detectada: {path}")
    
    if not path_obj.exists():
        raise FileNotFoundError(f"Arquivo de regras não encontrado: {path}")
    
    return str(path_obj)


def load_rules(path: str) -> RuleSet:
    """Carrega regras de forma segura prevenindo path traversal."""
    validated_path = _validate_rules_path(path)
    
    with open(validated_path, "r", encoding="utf-8") as f:
        data = yaml.safe_load(f)
    
    return RuleSet(**data)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--rules", required=True)
    args = parser.parse_args()
    try:
        rs = load_rules(args.rules)
        print(f"OK: {len(rs.rules)} regras carregadas do domínio '{rs.domain}' (v{rs.version}).")
    except ValidationError as ve:
        print("ERRO: Regras inválidas:")
        print(ve.json())


if __name__ == "__main__":
    main()
