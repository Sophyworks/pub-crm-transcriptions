# Seu CRM já sabe por que você perde vendas

Se você usa um CRM (como o GoHighLevel) e seu time conversa por texto e áudio, tem ali um mapa pronto: **o que o cliente perguntou, o que foi respondido e onde a venda parou.** Este projeto monta esse mapa.

Feito para distribuidores, revendedores e quem vende no dia a dia pelo WhatsApp.

![Painel de exemplo, com dados inventados](docs/painel.png)

## O que você vai ver

- **Números:** quantos receberam preço, quantos compraram, quantos compraram de novo.
- **Mapa de objeções:** "já tenho fornecedor", "agora não", "o frete não compensa", com percentuais.
- **Pergunta e resposta:** o que o cliente disse, o que seu time respondeu e como responder melhor.
- **Gráfico por segmento:** toque em um segmento para ver os tipos de cliente dentro dele.
- **Filtros fixos no topo** e agrupamento por objeção, vendedor, segmento ou passo do funil.
- **Próxima ação de cada cliente**, em cartões ou tabela.

## Veja antes de instalar

Baixe o projeto e abra `docs/painel_exemplo.html` no navegador. Todos os dados ali são inventados.

## O caminho mais fácil: peça para a IA

Abra a pasta do projeto no [Claude Code](https://claude.com/claude-code) e cole o texto de [PROMPT.md](PROMPT.md). Ele explica, pergunta e roda os passos com você.

## O caminho manual

| Passo | Comando | O que acontece |
|---|---|---|
| Preparar | `python3 -m venv .venv && source .venv/bin/activate && pip install -r requirements.txt` | Instala o necessário |
| Configurar | `cp .env.exemplo .env` e `cp config.exemplo.json config.json` | Suas chaves e o seu negócio |
| 0. Checar | `python 0_diagnostico.py` | Boletim de viabilidade da sua conta (só leitura, ~2 min) |
| 1. Baixar | `python 1_exportar.py` | Copia conversas e áudios do CRM (só leitura) |
| 2. Ouvir | `python 2_transcrever.py` | Áudio vira texto no seu computador |
| 3. Entender | `python 3_fichas.py enviar` e depois `coletar` | A IA preenche uma ficha por conversa |
| 4. Ver | `python 4_painel.py` | Gera `dados/painel.html` |

No `config.json` você escreve o que sua empresa vende, o nome do seu funil, sua meta e as objeções do seu mercado.

**Passo 0, o diagnóstico:** antes de baixar tudo, ele confere 11 indicadores com as mesmas faixas para qualquer conta (além dos acessos): volume de leads, resultados registrados, vendas, motivo de perda, responsável, duplicatas, conversas, respostas, áudios presentes e áudios que ainda abrem. Cada indicador sai em verde, amarelo ou vermelho com o que fazer, e no fim vem um veredito. O boletim (`dados/diagnostico.html`) tem só contagens, sem dados pessoais. As faixas são uma primeira proposta; ajuste em `INDICADORES` no `0_diagnostico.py`.

**Custos:** os passos 0, 1, 2 e 4 não têm cobrança por uso. O passo 3 usa a API da Anthropic (cobrada por uso) ou o seu plano do Claude Code.

## Antes de acreditar nos números

- [ ] Baixou conversas com e sem áudio, ganhas, perdidas e abertas?
- [ ] As datas cobrem o período que você quer estudar?
- [ ] Conferiu umas 10 fichas contra as conversas originais?

Com poucas vendas, o que aparece é uma pista para investigar.

## Privacidade (leia)

- Conversas de clientes são **dados pessoais**. Tudo que é real fica em `dados/`, que o git ignora.
- O painel sai **sem nomes** por padrão. Mesmo assim, revise os textos antes de mostrar: a máscara automática não pega todo nome ou endereço.
- No passo 3, o texto das conversas é enviado à Anthropic. Os áudios não saem do seu computador na transcrição.
- Confira se você pode tratar esses dados (LGPD).
- Vai contribuir com o projeto? Rode `git config core.hooksPath .githooks`. Ele barra commits com dados pessoais.

## Usa outro CRM?

Gere o arquivo `dados/conversas.json` no formato de [docs/formato.md](docs/formato.md) e comece pelo passo 2.

Licença MIT.
