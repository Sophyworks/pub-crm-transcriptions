"""Funcoes usadas por todos os passos. Dados reais ficam sempre em dados/."""
import json
import os
import re

DADOS = "dados"


def config() -> dict:
    caminho = "config.json" if os.path.exists("config.json") else "config.exemplo.json"
    with open(caminho, encoding="utf-8") as f:
        return json.load(f)


def ler(caminho, padrao=None):
    if not os.path.exists(caminho):
        return padrao
    with open(caminho, encoding="utf-8") as f:
        return json.load(f)


def gravar(caminho, valor) -> None:
    os.makedirs(os.path.dirname(caminho) or ".", exist_ok=True)
    with open(caminho + ".tmp", "w", encoding="utf-8") as f:
        json.dump(valor, f, ensure_ascii=False, indent=1)
    os.replace(caminho + ".tmp", caminho)


PADROES_PESSOAIS = {
    "e-mail": r"[\w.+-]+@[\w-]+\.[\w.]+",
    "documento": r"\b\d{2}\.?\d{3}\.?\d{3}/\d{4}-?\d{2}\b|\b\d{3}\.\d{3}\.\d{3}-\d{2}\b|\b\d{14}\b",
    "telefone": r"(?:\+?55[\s-]?)?\(?\b\d{2}\)?[\s-]?9?\d{4}[\s-]?\d{4}\b",
    "link": r"https?://\S+",
}


def mascarar(texto: str) -> str:
    for rotulo, padrao in PADROES_PESSOAIS.items():
        texto = re.sub(padrao, f"[{rotulo}]", texto)
    return texto


def esquema(cfg: dict) -> dict:
    """Formato fixo da ficha de cada conversa."""
    def obj(props):
        return {"type": "object", "properties": props, "required": list(props), "additionalProperties": False}

    txt = {"type": "string"}
    sim_nao = {"type": "boolean"}
    return obj({
        "tipo_contato": {"type": "string", "enum": ["lead", "fora_do_perfil", "nao_e_lead"]},
        "tipo_cliente": {"type": "string", "description": "categoria curta, ex.: mercado, loja, bar"},
        "etapas": obj({e["id"]: obj({"alcancada": sim_nao, "data": txt, "evidencia": txt}) for e in cfg["etapas"]}),
        "objecao": obj({
            "categoria": {"type": "string", "enum": [o["id"] for o in cfg["objecoes"]]},
            "subtema": txt,
            "pergunta_do_cliente": {"type": "string", "description": "frase do cliente, ou vazio"},
            "resposta_dada": {"type": "string", "description": "o que o vendedor respondeu, resumido"},
            "resposta_sugerida": {"type": "string", "description": "como responder neste caso, 1 ou 2 frases"},
        }),
        "proximo_passo": {"type": "string", "enum": ["confirmado", "proposto", "nenhum"],
                          "description": "confirmado: o cliente aceitou ou indicou dia ou hora; proposto: so o vendedor propos dia ou hora; nenhum: sem dia nem hora"},
        "proxima_acao": txt,
        "acerto": txt,
        "erro": txt,
        "resumo": txt,
    })
