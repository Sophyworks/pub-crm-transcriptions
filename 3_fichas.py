"""Passo 3: uma ficha por conversa.

  python 3_fichas.py preparar   monta o texto de cada conversa em dados/conversas/ (sem custo)
  python 3_fichas.py enviar     envia em lote para o Claude Sonnet (usa ANTHROPIC_API_KEY)
  python 3_fichas.py coletar    grava as fichas em dados/fichas/

Sem chave de API: depois de 'preparar', peca ao Claude Code para preencher as fichas (veja PROMPT.md).
"""
import argparse
import os

from dotenv import load_dotenv

from comum import DADOS, config, esquema, gravar, ler

MODELO = "claude-sonnet-5-5"


def instrucoes(cfg: dict) -> str:
    etapas = "\n".join(f"- {e['id']}: {e['regra']}" for e in cfg["etapas"])
    objecoes = "\n".join(f"- {o['id']}: {o['descricao']} Subtemas: {', '.join(o['subtemas']) or '-'}" for o in cfg["objecoes"])
    return (f"Voce analisa conversas de venda. Negocio: {cfg['negocio']}\nMeta: {cfg['meta']}\n\n"
            f"Etapas (marque so com evidencia na conversa):\n{etapas}\n\n"
            f"Objecoes (escolha a UMA que mais travou; reaproveite os subtemas, crie outro so se nenhum servir):\n{objecoes}\n\n"
            "Nao invente: campo sem informacao fica vazio. Nao copie telefone, documento, e-mail nem endereco. "
            "Proximo passo so conta com dia ou hora especificos; 'depois', 'semana que vem' ou 'em breve' sao nenhum. "
            "Linhas [AUDIO] sao transcricoes automaticas e podem ter erros. NOTA e SISTEMA sao registros internos.")


def preparar() -> list[str]:
    textos = ler(f"{DADOS}/transcricoes.json", {})
    os.makedirs(f"{DADOS}/conversas", exist_ok=True)
    ids = []
    for c in ler(f"{DADOS}/conversas.json", []):
        linhas = []
        for m in sorted(c["mensagens"], key=lambda m: m["data"]):
            texto = m["texto"].strip()
            if m["tem_audio"]:
                fala = " ".join(textos.get(a, "") for a in m["audios"]).strip()
                texto = f"[AUDIO] {fala}" if fala else "[AUDIO SEM TEXTO]"
            if texto and m["de"] != "sistema":
                linhas.append(f"{m['data'][:16].replace('T', ' ')} | {m['de'].upper()} | {texto}")
        if linhas:
            with open(f"{DADOS}/conversas/{c['id']}.txt", "w", encoding="utf-8") as f:
                f.write("\n".join(linhas))
            ids.append(c["id"])
    print(f"{len(ids)} conversas prontas em {DADOS}/conversas/")
    return ids


def enviar(limite: int) -> None:
    import anthropic

    cfg = config()
    ids = [i for i in preparar() if not os.path.exists(f"{DADOS}/fichas/{i}.json")]
    ids = ids[:limite] if limite else ids
    pedidos = []
    for i in ids:
        with open(f"{DADOS}/conversas/{i}.txt", encoding="utf-8") as f:
            conversa = f.read()
        pedidos.append({"custom_id": i, "params": {
            "model": MODELO, "max_tokens": 16000, "system": instrucoes(cfg),
            "output_config": {"effort": "medium", "format": {"type": "json_schema", "schema": esquema(cfg)}},
            "messages": [{"role": "user", "content": f"<conversa>\n{conversa}\n</conversa>\nPreencha a ficha."}],
        }})
    if not pedidos:
        print("Nada novo para enviar.")
        return
    lote = anthropic.Anthropic().messages.batches.create(requests=pedidos)
    gravar(f"{DADOS}/lote.json", {"id": lote.id})
    print(f"{len(pedidos)} conversas enviadas. Rode 'python 3_fichas.py coletar' mais tarde.")


def coletar() -> None:
    import json

    import anthropic

    cliente = anthropic.Anthropic()
    lote = cliente.messages.batches.retrieve(ler(f"{DADOS}/lote.json")["id"])
    if lote.processing_status != "ended":
        print("Ainda processando. Tente daqui a alguns minutos.")
        return
    ok = falhas = 0
    for r in cliente.messages.batches.results(lote.id):
        if r.result.type == "succeeded" and r.result.message.stop_reason == "end_turn":
            texto = next(b.text for b in r.result.message.content if b.type == "text")
            gravar(f"{DADOS}/fichas/{r.custom_id}.json", json.loads(texto))
            ok += 1
        else:
            falhas += 1
    print(f"{ok} fichas gravadas | {falhas} falharam (rode 'enviar' de novo para elas)")


if __name__ == "__main__":
    load_dotenv()
    p = argparse.ArgumentParser()
    p.add_argument("acao", choices=["preparar", "enviar", "coletar"])
    p.add_argument("--limite", type=int, default=0)
    a = p.parse_args()
    preparar() if a.acao == "preparar" else enviar(a.limite) if a.acao == "enviar" else coletar()
