"""Passo 4: gera o painel em um unico arquivo HTML.

  python 4_painel.py --exemplo        painel com dados inventados (para conhecer)
  python 4_painel.py                  seu painel, sem nomes (padrao seguro para mostrar)
  python 4_painel.py --com-nomes      com nomes e links do CRM (so para uso interno)
"""
import argparse
import json

from comum import DADOS, config, esquema, gravar, ler, mascarar


def mascarar_tudo(v):
    if isinstance(v, str):
        return mascarar(v)
    if isinstance(v, dict):
        return {k: mascarar_tudo(x) for k, x in v.items()}
    return v


def segmento(tipo: str, regras: list) -> str:
    """Agrupa o tipo de cliente (texto livre) nos segmentos do config. Vale a primeira regra que bater."""
    texto = (tipo or "").lower().strip()
    if not texto:
        return "Não informado"
    return next((s["nome"] for s in regras if any(p in texto + " " for p in s["palavras"])), "Outros")


def leads_reais(cfg, com_nomes):
    import jsonschema

    formato, vendedores, leads = esquema(cfg), {}, []
    nomes = ler(f"{DADOS}/vendedores.json", {})  # opcional: {"id do usuario": "Nome"}
    for c in ler(f"{DADOS}/conversas.json", []):
        ficha = ler(f"{DADOS}/fichas/{c['id']}.json")
        if not ficha:
            continue
        try:
            jsonschema.validate(ficha, formato)
        except jsonschema.ValidationError as erro:
            print(f"ficha {c['id']} fora do formato: {erro.message[:90]}")
            continue
        letra = vendedores.setdefault(c["vendedor"], f"Vendedor {len(vendedores) + 1}")
        leads.append({
            "nome": c["nome"] if com_nomes else f"Cliente {len(leads) + 1:03d}",
            "vendedor": nomes.get(c["vendedor"], letra) if com_nomes else letra,
            "link": c.get("link", "") if com_nomes else "",
            "ficha": ficha if com_nomes else mascarar_tudo(ficha),
        })
    return leads


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--exemplo", action="store_true")
    p.add_argument("--com-nomes", action="store_true")
    a = p.parse_args()
    cfg = config()
    if a.exemplo:
        cfg = ler("config.exemplo.json")
        leads, saida = ler("exemplo/leads.json"), "docs/painel_exemplo.html"
        aviso = "Dados inventados, só para demonstração."
    else:
        leads, saida = leads_reais(cfg, a.com_nomes), f"{DADOS}/painel.html"
        aviso = "Uso interno: contém nomes de clientes." if a.com_nomes else "Nomes trocados. Revise os textos antes de mostrar a alguém."
    if not leads:
        raise SystemExit("Nenhuma ficha encontrada. Rode o passo 3 primeiro.")
    for lead in leads:
        lead["segmento"] = segmento(lead["ficha"]["tipo_cliente"], cfg.get("segmentos", []))
    dados = json.dumps({"aviso": aviso, "etapas": cfg["etapas"], "objecoes": cfg["objecoes"], "leads": leads},
                       ensure_ascii=False).replace("</", "<\\/")
    with open("painel_modelo.html", encoding="utf-8") as f:
        html = f.read().replace("__DADOS__", dados)
    with open(saida, "w", encoding="utf-8") as f:
        f.write(html)
    print(f"{len(leads)} leads -> {saida}")


if __name__ == "__main__":
    main()
