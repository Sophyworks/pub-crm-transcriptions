"""Cria exemplo/leads.json com dados 100% inventados. Rode da raiz: python exemplo/gerar_exemplo.py"""
import json
import random

random.seed(7)
cfg = json.load(open("config.exemplo.json", encoding="utf-8"))
FALAS = {
    "mais caro que o atual": ("Esse preço está acima do que eu pago hoje.", "Enviou a tabela de novo.", "Mostre a diferença por unidade vendida e proponha uma caixa para testar."),
    "pedido minimo alto": ("Esse mínimo é muito para começar.", "Explicou a regra da empresa.", "Ofereça um primeiro pedido menor, com retirada."),
    "sem margem para revender": ("Não sobra margem para mim.", "Disse que o produto é de qualidade.", "Monte o preço de revenda junto, com o markup do bairro."),
    "marca que o cliente final pede": ("Meu cliente só pede a outra marca.", "Falou mal do concorrente.", "Entre com um item complementar."),
    "contrato ou fidelidade": ("Tenho acordo com outro fornecedor.", "Encerrou a conversa.", "Marque retorno para o fim do acordo."),
    "estoque cheio": ("Estou estocado, só mês que vem.", "Disse que ficava à disposição.", "Marque dia e hora no mês que vem."),
    "sem caixa": ("Agora o caixa está apertado.", "Insistiu para fechar hoje.", "Ofereça pedido pequeno ou prazo."),
    "volto depois": ("Depois eu te chamo.", "Respondeu: tudo bem.", "Pergunte quando e anote."),
    "sócio ou gerente": ("Preciso ver com meu sócio.", "Aguardou.", "Peça para falar os três juntos."),
    "setor de compras": ("Quem decide é o setor de compras.", "Mandou o catálogo para o balcão.", "Peça o contato de compras."),
    "prazo longo": ("Quinze dias é muito tempo.", "Prometeu tentar antes.", "Informe o prazo real e combine retirada."),
    "frete caro": ("Com o frete não compensa.", "Manteve o frete.", "Componha um pedido que dilua o frete."),
    "atraso na entrega": ("Já era para ter chegado.", "Pediu desculpa.", "Dê uma data confirmada e resolva a entrega hoje."),
    "pede amostra": ("Tem amostra para eu testar?", "Condicionou a um pedido.", "Mande uma amostra com data para ouvir o resultado."),
    "dúvida técnica": ("Serve para o meu uso?", "Enviou o catálogo inteiro.", "Responda a dúvida e envie só a ficha do item."),
    "sumiu depois do preço": ("", "Perguntou se tinha analisado.", "Faça uma pergunta de sim ou não sobre um item."),
    "nunca respondeu": ("", "Mandou um bom dia.", "Tente outro canal ou outro horário."),
    "preço não enviado": ("Pode me mandar a tabela?", "Pediu uma ligação antes.", "Envie a tabela hoje."),
    "retorno esquecido": ("Fiquei esperando vocês.", "Retomou meses depois.", "Defina o dono e a data do retorno."),
}
ids = [e["id"] for e in cfg["etapas"]]
leads = []
for n in range(1, 81):
    alcance = random.choices(range(7), weights=[15, 22, 12, 36, 6, 3, 6])[0]
    comprou = alcance >= 4
    obj = random.choice([o for o in cfg["objecoes"] if o["id"] != "nenhuma"])
    if comprou:
        obj = cfg["objecoes"][-1]
    sub = random.choice(obj["subtemas"]) if obj["subtemas"] else ""
    pergunta, dada, sugerida = FALAS.get(sub, ("", "", obj["como_responder"]))
    leads.append({"nome": f"Cliente {n:03d}", "vendedor": random.choice(["Vendedor 1", "Vendedor 2", "Vendedor 3"]), "link": "", "ficha": {
        "tipo_contato": "lead",
        "tipo_cliente": random.choice(["mercado", "loja de bairro", "bar e restaurante", "revendedor"]),
        "etapas": {e: {"alcancada": i < alcance, "data": "", "evidencia": ""} for i, e in enumerate(ids)},
        "objecao": {"categoria": obj["id"], "subtema": sub, "pergunta_do_cliente": pergunta, "resposta_dada": dada, "resposta_sugerida": sugerida},
        "proximo_passo": random.choices(["confirmado", "proposto", "nenhum"], weights=[5, 3, 2] if comprou else [1, 3, 10])[0],
        "proxima_acao": "Marcar a reposição." if comprou else sugerida,
        "acerto": "Respondeu no mesmo dia.", "erro": "" if comprou else "Não marcou o próximo passo.",
        "resumo": "Exemplo inventado para demonstrar o painel."}})
json.dump(leads, open("exemplo/leads.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(len(leads), "leads inventados")
