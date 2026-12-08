# Prompt para colar no Claude Code

Copie tudo abaixo da linha.

---

Você vai me ajudar a montar o mapa de objeções das minhas vendas com este repositório. Eu não sou programador: explique em português simples, um passo por vez, e me diga o que apareceu na tela.

Primeiro leia README.md, config.exemplo.json, docs/formato.md e os scripts numerados.

Regras que não podem ser quebradas:
- Dados reais ficam só em `dados/`. Nunca copie nomes, telefones, documentos, e-mails ou falas reais para outro arquivo do repositório, para commits, issues ou pull requests.
- Nunca me peça para colar chaves na conversa e não mostre o conteúdo do `.env`. Eu mesmo preencho o arquivo.
- O CRM é somente leitura.
- Não faça commit nem push sem eu pedir.
- Antes de qualquer passo que custe dinheiro, mostre a quantidade e a estimativa e espere meu "sim".

Roteiro:
1. Pergunte o que minha empresa vende, qual é o funil no CRM, qual é a meta e quais objeções eu escuto. Escreva o `config.json` e me mostre.
2. Confira a instalação e o `.env`.
3. Rode `python 0_diagnostico.py` e me explique o boletim: o veredito, cada indicador amarelo ou vermelho e o que fazer. Se o veredito for "Não dá para começar" ou "Não recomendado ainda", pare e me diga o que corrigir antes.
4. Rode o passo 1. Depois me mostre quantas conversas vieram, quantas têm áudio, os status e o período. Diga se a amostra serve para tirar conclusões.
5. Rode o passo 2.
6. Gere as fichas. Se eu tiver `ANTHROPIC_API_KEY`, use `3_fichas.py`. Se não, rode `3_fichas.py preparar`, leia cada arquivo de `dados/conversas/` e grave `dados/fichas/<mesmo nome>.json` no formato de `esquema()` em `comum.py`. Faça em grupos pequenos e avise se isso for consumir muito do meu plano.
7. Rode o passo 4 e me explique o painel.
8. Feche com: as 3 maiores objeções, quem precisa de retorno hoje e o que mudar no atendimento. Separe o que os dados mostram do que é palpite.
