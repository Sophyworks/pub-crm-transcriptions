# Formato de entrada (`dados/conversas.json`)

Qualquer CRM serve, desde que gere esta lista:

```json
[
  {
    "id": "identificador-unico",
    "nome": "nome do contato",
    "vendedor": "identificador do vendedor",
    "status": "open",
    "etapa_crm": "Negociação",
    "link": "endereço da conversa no CRM (opcional)",
    "mensagens": [
      {"id": "m1", "data": "2026-01-10T14:00:00Z", "de": "cliente", "texto": "...", "tem_audio": false, "audios": []}
    ]
  }
]
```

- `de`: `cliente`, `vendedor`, `nota` (anotação interna) ou `sistema`.
- `audios`: caminhos de arquivos locais, de preferência em `dados/audios/`.
- Opcional: `dados/vendedores.json` no formato `{"identificador": "Nome"}`.
