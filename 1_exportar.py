"""Passo 1: baixa conversas e audios do GoHighLevel (somente leitura) para dados/.

Usa outro CRM? Gere o seu proprio dados/conversas.json no formato descrito em docs/formato.md.
"""
import argparse
import os

from dotenv import load_dotenv

from comum import DADOS, config, gravar, ler
from ghl.enrichment import OpportunityEnricher
from ghl.ghl_client import GHLClient
from ghl.media_store import classify_message, download_audio, extract_attachment_urls

SAIDA = f"{DADOS}/conversas.json"


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--max", type=int, default=0, help="limita as conversas olhadas (0 = todas)")
    args = p.parse_args()
    load_dotenv()
    token, local = os.getenv("GHL_ACCESS_TOKEN"), os.getenv("GHL_LOCATION_ID")
    if not token or not local:
        raise SystemExit("Preencha GHL_ACCESS_TOKEN e GHL_LOCATION_ID no arquivo .env")
    cfg = config()
    client = GHLClient(token)
    oportunidades = OpportunityEnricher(client, local, client.get_pipelines_map(local), cfg["funis"])
    salvas = {c["id"]: c for c in ler(SAIDA, [])}
    conversas = client.list_conversations(local, max_items=args.max)
    print(f"{len(conversas)} conversas na conta. Filtrando funis: {cfg['funis']}", flush=True)

    novas = 0
    for n, conv in enumerate(conversas, 1):
        if n % 50 == 0:
            print(f"{n}/{len(conversas)} | no funil: {len(salvas)}", flush=True)
        ultima = conv.get("lastMessageDate")
        if salvas.get(conv["id"], {}).get("ultima") == ultima:
            continue
        meta = oportunidades.get_meta(conv.get("contactId", ""))
        if not oportunidades.matches_funnel(meta):
            continue
        mensagens = []
        for m in client.list_messages(conv["id"]):
            urls = extract_attachment_urls(m.get("attachments"))
            audios = [f for i, u in enumerate(urls) if (f := download_audio(u, f"{m['id']}_{i}", f"{DADOS}/audios"))]
            sistema, nota, tem_audio = classify_message(m, urls, audios)
            de = "sistema" if sistema else "nota" if nota else "cliente" if m.get("direction") == "inbound" else "vendedor"
            mensagens.append({"id": m["id"], "data": m.get("dateAdded", ""), "de": de,
                              "texto": m.get("body") or "", "tem_audio": tem_audio, "audios": audios})
        salvas[conv["id"]] = {
            "id": conv["id"],
            "nome": conv.get("fullName") or conv.get("contactName") or "",
            "vendedor": meta.get("assignedTo", ""),
            "status": meta.get("opportunityStatus", ""),
            "etapa_crm": meta.get("stageName", ""),
            "link": f"{cfg['crm_url']}/v2/location/{local}/conversations/conversations/{conv['id']}",
            "ultima": ultima,
            "mensagens": mensagens,
        }
        novas += 1
        if novas % 25 == 0:
            gravar(SAIDA, list(salvas.values()))
    gravar(SAIDA, list(salvas.values()))
    print(f"Pronto: {len(salvas)} conversas em {SAIDA} ({novas} novas ou atualizadas)")


if __name__ == "__main__":
    main()
