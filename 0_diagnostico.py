"""Passo 0: diagnóstico padronizado de viabilidade de uma conta GoHighLevel (somente leitura).

Mesmos indicadores e mesmas faixas para qualquer conta. Não grava dados pessoais:
o relatório tem só contagens e percentuais.

  python 0_diagnostico.py                 usa os funis do config.json
  python 0_diagnostico.py --amostra 40    conversas sorteadas para os indicadores de mensagem

Saída: dados/diagnostico.json e dados/diagnostico.html
"""
import argparse
import json
import os
import random
import statistics
from collections import Counter
from datetime import datetime, timedelta, timezone

import requests
from dotenv import load_dotenv

from comum import DADOS, config, gravar
from ghl.ghl_client import GHLClient
from ghl.media_store import AUDIO_EXTENSIONS, extract_attachment_urls

VERDE, AMARELO, VERMELHO, INFO = "ok", "atenção", "crítico", "info"

# id, nome, unidade, faixa (verde a partir de, amarelo a partir de), maior é melhor, o que fazer se não estiver verde
INDICADORES = [
    ("volume", "Leads maduros nos últimos 90 dias", "leads", (100, 30), True,
     "Amplie a janela de datas ou junte funis. Com poucos leads, os padrões não se sustentam."),
    ("desfecho", "Leads maduros com resultado registrado (ganho, perdido ou abandonado)", "%", (50, 20), True,
     "Peça ao time para fechar as oportunidades no CRM. Sem resultado, não há como comparar quem compra."),
    ("ganhos", "Vendas registradas entre os leads maduros", "vendas", (20, 5), True,
     "Com poucas vendas, use o diagnóstico para agir em cada lead, não para tirar regras."),
    ("motivo_perda", "Perdidos com motivo de perda preenchido", "%", (70, 30), True,
     "Torne o motivo de perda obrigatório no CRM."),
    ("responsavel", "Oportunidades com vendedor responsável", "%", (90, 60), True,
     "Atribua um responsável a cada oportunidade."),
    ("duplicadas", "Contatos com mais de uma oportunidade no funil", "%", (5, 15), False,
     "Revise duplicatas; a análise usa uma oportunidade por contato."),
    ("conversa", "Leads com conversa encontrada", "%", (80, 50), True,
     "Conecte o canal de mensagens (WhatsApp) ao CRM; sem conversa não há o que analisar."),
    ("resposta", "Leads em que o cliente respondeu", "%", (50, 25), True,
     "Pouca resposta indica problema no primeiro contato; o diagnóstico vai concentrar as travas aí."),
    ("mensagens", "Mensagens por conversa (mediana)", "msgs", (10, 4), True,
     "Conversas curtas dão fichas pobres; registre ligações e combinações no CRM."),
    ("audio_presente", "Conversas com áudio", "%", None, True, ""),
    ("audio_disponivel", "Áudios que ainda podem ser baixados", "%", (80, 40), True,
     "Os links expiram. Ligue o recebimento em tempo real e baixe cada áudio na hora."),
]


def iso(v):
    if not v:
        return None
    if isinstance(v, (int, float)):
        return datetime.fromtimestamp(v / 1000, timezone.utc)
    return datetime.fromisoformat(str(v).replace("Z", "+00:00"))


def avaliar(valor, faixa, maior_melhor):
    if faixa is None or valor is None:
        return INFO
    verde, amarelo = faixa
    if maior_melhor:
        return VERDE if valor >= verde else AMARELO if valor >= amarelo else VERMELHO
    return VERDE if valor <= verde else AMARELO if valor <= amarelo else VERMELHO


def pct(a, b):
    return round(100 * a / b) if b else None


def oportunidades(client, local, pipeline_id):
    lista, params = [], {"location_id": local, "pipeline_id": pipeline_id, "limit": 100}
    while True:
        r = client.get("/opportunities/search", params=params)
        lista += r.get("opportunities", [])
        meta = r.get("meta", {})
        if not meta.get("nextPage") or not r.get("opportunities"):
            return lista
        params.update(startAfter=meta["startAfter"], startAfterId=meta["startAfterId"])


def audio_abre(url):
    try:
        r = requests.get(url, stream=True, timeout=20)
        r.close()
        return r.status_code == 200
    except requests.RequestException:
        return False


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--amostra", type=int, default=40)
    a = p.parse_args()
    load_dotenv()
    cfg = config()
    token, local = os.getenv("GHL_ACCESS_TOKEN"), os.getenv("GHL_LOCATION_ID")
    if not token or not local:
        raise SystemExit("Preencha GHL_ACCESS_TOKEN e GHL_LOCATION_ID no arquivo .env")
    client, acessos = GHLClient(token), {}

    def tenta(nome, f):
        try:
            v = f()
            acessos[nome] = True
            return v
        except Exception as erro:  # um acesso negado vira resultado, não queda
            acessos[nome] = False
            print(f"sem acesso a {nome}: {str(erro)[:90]}")
            return None

    funis = tenta("funis", lambda: client.get_pipelines_map(local)) or {}
    usuarios = tenta("usuários", lambda: client.get("/users/", params={"locationId": local}).get("users", [])) or []
    alvo = [(i, f) for i, f in funis.items() if any(n.lower() in f["name"].lower() for n in cfg["funis"])]
    opps = []
    for pid, _ in alvo:
        opps += tenta("oportunidades", lambda: oportunidades(client, local, pid)) or []

    hoje = datetime.now(timezone.utc)
    corte = hoje - timedelta(days=cfg.get("dias_meta", 45))
    maduras = [o for o in opps if iso(o.get("createdAt")) and iso(o["createdAt"]) <= corte]
    recentes = [o for o in maduras if iso(o["createdAt"]) > corte - timedelta(days=90)]
    fechadas = [o for o in maduras if o.get("status") != "open"]
    perdidas = [o for o in maduras if o.get("status") == "lost"]
    por_contato = Counter(o.get("contactId") for o in opps)

    random.seed(7)
    amostra = random.sample(recentes or maduras, min(a.amostra, len(recentes or maduras)))
    com_conversa = resposta = 0
    n_msgs, tipos, urls = [], Counter(), []
    com_audio = 0
    for o in amostra:
        convs = tenta("conversas", lambda: client.get("/conversations/search", params={"locationId": local, "contactId": o["contactId"]}).get("conversations", [])) or []
        if not convs:
            continue
        com_conversa += 1
        msgs = tenta("mensagens", lambda: client.list_messages(convs[0]["id"])) or []
        n_msgs.append(len(msgs))
        resposta += any(m.get("direction") == "inbound" and "ACTIVITY" not in str(m.get("messageType")) for m in msgs)
        tipos.update(m.get("messageType", "?") for m in msgs)
        achou = [u for m in msgs for u in extract_attachment_urls(m.get("attachments"))
                 if os.path.splitext(u.split("?")[0])[1].lower() in AUDIO_EXTENSIONS]
        com_audio += bool(achou)
        urls += achou
    teste = random.sample(urls, min(30, len(urls)))
    abertos = sum(audio_abre(u) for u in teste)

    valores = {
        "volume": len(recentes),
        "desfecho": pct(len(fechadas), len(maduras)),
        "ganhos": sum(o.get("status") == "won" for o in maduras),
        "motivo_perda": pct(sum(bool(o.get("lostReasonId")) for o in perdidas), len(perdidas)),
        "responsavel": pct(sum(bool(o.get("assignedTo")) for o in opps), len(opps)),
        "duplicadas": pct(sum(1 for v in por_contato.values() if v > 1), len(por_contato)),
        "conversa": pct(com_conversa, len(amostra)),
        "resposta": pct(resposta, com_conversa),
        "mensagens": round(statistics.median(n_msgs)) if n_msgs else None,
        "audio_presente": pct(com_audio, com_conversa),
        "audio_disponivel": pct(abertos, len(teste)),
    }
    resultado = [{"id": i, "nome": n, "valor": valores[i], "unidade": u, "status": avaliar(valores[i], f, m),
                  "faixa": f, "maior_melhor": m, "acao": acao} for i, n, u, f, m, acao in INDICADORES]
    vermelhos = sum(r["status"] == VERMELHO for r in resultado)
    amarelos = sum(r["status"] == AMARELO for r in resultado)
    if not all(acessos.values()) or not alvo:
        veredito = "Não dá para começar: falta acesso ou o funil não foi encontrado."
    elif vermelhos >= 2:
        veredito = "Não recomendado ainda: corrija os pontos críticos antes de analisar."
    elif vermelhos or amarelos >= 3:
        veredito = "Viável com ressalvas: a análise funciona, mas leia os avisos."
    else:
        veredito = "Pronto para analisar."
    relatorio = {
        "gerado_em": hoje.strftime("%Y-%m-%d %H:%M UTC"),
        "funis": [f["name"] for _, f in alvo] or cfg["funis"],
        "acessos": acessos,
        "contexto": {"oportunidades_no_funil": len(opps), "maduras": len(maduras), "amostra_conversas": len(amostra),
                     "audios_testados": len(teste), "usuarios": len(usuarios),
                     "status": dict(Counter(o.get("status") for o in maduras)),
                     "canais": dict(tipos.most_common(6))},
        "indicadores": resultado,
        "veredito": veredito,
    }
    gravar(f"{DADOS}/diagnostico.json", relatorio)
    with open("diagnostico_modelo.html", encoding="utf-8") as f:
        html = f.read().replace("__DADOS__", json.dumps(relatorio, ensure_ascii=False).replace("</", "<\\/"))
    with open(f"{DADOS}/diagnostico.html", "w", encoding="utf-8") as f:
        f.write(html)
    print(veredito)
    for r in resultado:
        print(f"  [{r['status']:8}] {r['nome']}: {r['valor']} {r['unidade']}")


if __name__ == "__main__":
    main()
