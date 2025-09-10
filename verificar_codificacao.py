import os
from typing import Iterable

import chardet


def listar_arquivos(root: str, exts: Iterable[str]) -> Iterable[str]:
    for raiz, _, arquivos in os.walk(root):
        for arquivo in arquivos:
            if any(arquivo.endswith(ext) for ext in exts):
                yield os.path.join(raiz, arquivo)


def verificar_codificacao(caminho_arquivo: str) -> str | None:
    try:
        with open(caminho_arquivo, "rb") as f:
            resultado = chardet.detect(f.read())
            return resultado.get("encoding")
    except Exception:
        return None


if __name__ == "__main__":
    projeto = os.getcwd()
    exts = [".py", ".txt", ".html", ".js", ".css"]
    for caminho in listar_arquivos(projeto, exts):
        enc = verificar_codificacao(caminho)
        if enc and enc.lower() != "utf-8":
            print(f"[ALERTA] {caminho} está codificado como {enc}")
