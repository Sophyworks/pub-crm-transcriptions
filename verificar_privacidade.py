"""Barra dados pessoais e chaves antes do commit.

Uso: python verificar_privacidade.py
Opcional: liste em dados/termos_privados.txt (um por linha) nomes que nunca podem aparecer.
"""
import os
import re
import subprocess
import sys

from comum import DADOS, PADROES_PESSOAIS

IGNORAR = {"LICENSE", "docs/painel.png"}
CHAVES = {"chave": r"\b(pit-[0-9a-f-]{20,}|sk-ant-[\w-]{20,}|eyJ[\w-]{30,}\.[\w-]{10,})"}
LINKS_OK = ("claude.com", "app.gohighlevel.com", "services.leadconnectorhq.com")


def arquivos() -> list[str]:
    saida = subprocess.run(["git", "ls-files", "-co", "--exclude-standard"], capture_output=True, text=True, check=True)
    return [a for a in saida.stdout.splitlines() if a not in IGNORAR and os.path.isfile(a)]


def main() -> int:
    termos = []
    if os.path.exists(f"{DADOS}/termos_privados.txt"):
        with open(f"{DADOS}/termos_privados.txt", encoding="utf-8") as f:
            termos = [t.strip().lower() for t in f if len(t.strip()) > 4]
    problemas = []
    for nome in arquivos():
        if nome.startswith(f"{DADOS}/"):
            problemas.append(f"{nome}: arquivo de dados nao pode ir para o git")
            continue
        try:
            with open(nome, encoding="utf-8") as f:
                texto = f.read()
        except UnicodeDecodeError:
            problemas.append(f"{nome}: arquivo binario, confira a mao")
            continue
        for rotulo, padrao in {**PADROES_PESSOAIS, **CHAVES}.items():
            for achado in re.finditer(padrao, texto):
                valor = achado.group(0)
                if rotulo == "link" and any(d in valor for d in LINKS_OK + ("http://", "https://{", "https?://")):
                    continue
                problemas.append(f"{nome}: possivel {rotulo}: {valor[:6]}...")
        problemas += [f"{nome}: termo privado encontrado" for t in termos if re.search(rf"\b{re.escape(t)}\b", texto.lower())]
    for p in problemas:
        print("BLOQUEADO", p)
    print("OK: nada encontrado." if not problemas else f"{len(problemas)} problema(s).")
    return 1 if problemas else 0


if __name__ == "__main__":
    sys.exit(main())
