"""Passo 2: transforma os audios em texto no seu computador. Pode parar e continuar."""
from comum import DADOS, gravar, ler

SAIDA = f"{DADOS}/transcricoes.json"


def main() -> None:
    from faster_whisper import WhisperModel

    feitos = ler(SAIDA, {})
    arquivos = [a for c in ler(f"{DADOS}/conversas.json", []) for m in c["mensagens"] for a in m["audios"]]
    fila = [a for a in arquivos if a not in feitos]
    print(f"{len(arquivos)} audios | {len(fila)} para transcrever")
    if not fila:
        return
    modelo = WhisperModel("small", device="cpu", compute_type="int8")
    for n, arquivo in enumerate(fila, 1):
        try:
            trechos, _ = modelo.transcribe(arquivo, language="pt", vad_filter=True)
            feitos[arquivo] = " ".join(t.text.strip() for t in trechos)
        except Exception as erro:  # um audio ruim nao para o lote
            print(f"falhou {arquivo}: {erro}")
        if n % 15 == 0 or n == len(fila):
            gravar(SAIDA, feitos)
            print(f"{n}/{len(fila)}", flush=True)


if __name__ == "__main__":
    main()
