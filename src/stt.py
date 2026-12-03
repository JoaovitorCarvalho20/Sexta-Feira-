"""Transcrição de fala em português com faster-whisper.

Uso como módulo:
    from stt import Transcritor
    texto = Transcritor().transcrever("tmp/teste.wav")

Uso na linha de comando:
    python src/stt.py arquivo.wav [modelo]
"""
import sys
import time
import wave

import numpy as np
from faster_whisper import WhisperModel


def ler_wav(caminho: str) -> np.ndarray:
    """Lê um WAV 16-bit mono 16 kHz e devolve float32 em [-1, 1]."""
    with wave.open(caminho, "rb") as w:
        dados = w.readframes(w.getnframes())
    return np.frombuffer(dados, dtype=np.int16).astype(np.float32) / 32768.0


class Transcritor:
    def __init__(self, modelo: str = "small"):
        # CPU com int8: leve e rápido o bastante para frases curtas.
        self.modelo = WhisperModel(modelo, device="cpu", compute_type="int8")

    def transcrever(self, audio) -> str:
        """audio: caminho de WAV 16 kHz mono ou array float32 mono a 16 kHz."""
        if isinstance(audio, str):
            audio = ler_wav(audio)
        segmentos, _ = self.modelo.transcribe(
            audio, language="pt", beam_size=5, vad_filter=True
        )
        return " ".join(s.text.strip() for s in segmentos).strip()


if __name__ == "__main__":
    arquivo = sys.argv[1]
    nome = sys.argv[2] if len(sys.argv) > 2 else "small"
    t0 = time.time()
    t = Transcritor(nome)
    t1 = time.time()
    texto = t.transcrever(arquivo)
    t2 = time.time()
    print(f"Texto: {texto}")
    print(f"(carregar modelo: {t1 - t0:.1f}s | transcrever: {t2 - t1:.1f}s)")
