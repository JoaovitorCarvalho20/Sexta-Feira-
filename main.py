"""Sexta-feira: assistente de voz. Escuta, detecta o nome, transcreve, responde e fala.

Uso (no ambiente .venv-wakeword):
    .venv-wakeword/bin/python main.py [limiar] [modelo_ollama] [camadas_gpu]

Fluxo:
    1. Fica ouvindo o microfone esperando a palavra "Sexta-feira".
    2. Apita, grava sua fala até o silêncio e transcreve com o Whisper.
    3. Pensa com o Ollama e responde em voz alta (Kokoro, voz pf_dora).
    4. Fica mais alguns segundos ouvindo sem precisar do nome (conversa seguida).
    5. Dizer "tchau" encerra a sessão. Ctrl+C também.
"""
import re
import subprocess
import sys
import time
from pathlib import Path

import numpy as np

RAIZ = Path(__file__).resolve().parent
sys.path.insert(0, str(RAIZ / "src"))

from openwakeword.model import Model  # noqa: E402

from brain import Cerebro  # noqa: E402
from captura import gravar_fala  # noqa: E402
from stt import Transcritor  # noqa: E402
from tts import Voz  # noqa: E402

MODELO_WAKE = RAIZ / "modelo_sexta/run1/sexta_feira.onnx"
LIMIAR = float(sys.argv[1]) if len(sys.argv) > 1 else 0.4
MODELO_LLM = sys.argv[2] if len(sys.argv) > 2 else "qwen2.5:7b"
# 0 = só CPU. A GTX 960 (4 GB) dá segfault ao carregar o 7B parcialmente na GPU.
NUM_GPU = int(sys.argv[3]) if len(sys.argv) > 3 else 0
NOME_USUARIO = "João"
ESPERA_CONVERSA = 6.0  # segundos esperando uma nova fala sem precisar do nome
BLOCO = 1280  # 80 ms a 16 kHz
PALAVRAS_SAIDA = ("tchau", "até logo", "encerrar")


def log(etapa: str, msg: str = "") -> None:
    print(f"[{time.strftime('%H:%M:%S')}] {etapa:<12} {msg}", flush=True)


def apito() -> None:
    """Som curto de 'estou ouvindo'."""
    t = np.linspace(0, 0.12, int(24000 * 0.12), endpoint=False)
    onda = (np.sin(2 * np.pi * 880 * t) * np.hanning(len(t)) * 0.4 * 32767).astype(np.int16)
    p = subprocess.Popen(["paplay", "--raw", "--rate=24000", "--channels=1",
                          "--format=s16le"], stdin=subprocess.PIPE)
    p.stdin.write(onda.tobytes())
    p.stdin.close()
    p.wait()


def esperar_nome(wake: Model) -> bool:
    """Bloqueia até ouvir 'Sexta-feira'. Devolve False se o microfone falhar."""
    nome = next(iter(wake.models))
    wake.reset()
    proc = subprocess.Popen(
        ["parecord", "--raw", "--rate=16000", "--channels=1", "--format=s16le",
         "--latency-msec=40"], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
    try:
        while True:
            dados = proc.stdout.read(BLOCO * 2)
            if len(dados) < BLOCO * 2:
                return False
            audio = np.frombuffer(dados, dtype=np.int16)
            score = float(wake.predict(audio)[nome])
            if score >= LIMIAR:
                log("detectou", f"Sexta-feira (pontuação {score:.2f})")
                return True
    finally:
        proc.terminate()
        proc.wait()


def limpar_transcricao(texto: str) -> str:
    """Tira o 'Sexta-feira' do começo, se o Whisper tiver transcrito junto."""
    return re.sub(r"^\s*sexta[\s-]*feira[\s,.!?:-]*", "", texto, flags=re.IGNORECASE).strip()


def eh_saida(texto: str) -> bool:
    t = texto.lower()
    return any(p in t for p in PALAVRAS_SAIDA)


def main() -> None:
    log("carregando", "modelos (primeira vez demora um pouco)...")
    wake = Model(wakeword_models=[str(MODELO_WAKE)], inference_framework="onnx")
    stt = Transcritor()
    cerebro = Cerebro(MODELO_LLM, nome_usuario=NOME_USUARIO, num_gpu=NUM_GPU)
    voz = Voz()
    log("pronta", f"limiar {LIMIAR}, modelo {MODELO_LLM}, gpu {NUM_GPU}. Diga 'Sexta-feira' (ou 'Sexta-feira, tchau' para sair).")

    try:
        while True:
            if not esperar_nome(wake):
                log("erro", "sem áudio do microfone (parecord parou)")
                break
            espera = 10.0
            while True:  # conversa seguida: sai quando ninguém fala mais
                apito()
                audio = gravar_fala(mostrar=False, espera=espera)
                if audio is None:
                    log("silêncio", "ninguém falou, voltando a esperar o nome")
                    break
                t0 = time.time()
                texto = limpar_transcricao(stt.transcrever(audio))
                log("transcreveu", f"{texto!r} ({time.time() - t0:.1f}s)")
                if len(texto) < 2:
                    log("ignorado", "nada compreensível")
                    break
                if eh_saida(texto):
                    voz.falar("Até logo, João! Foi um prazer ajudar.")
                    log("encerrou", "palavra de saída")
                    return
                t0 = time.time()
                try:
                    resposta = cerebro.responder(texto)
                except OSError as e:
                    log("erro", f"falha ao gerar resposta: {e}")
                    voz.falar("Não consegui pensar agora. Veja o erro no terminal.")
                    break
                log("respondeu", f"{resposta!r} ({time.time() - t0:.1f}s, {cerebro.ultimo_provedor})")
                voz.falar(resposta)
                espera = ESPERA_CONVERSA
    except KeyboardInterrupt:
        pass
    log("fim", "sessão encerrada")


if __name__ == "__main__":
    main()
