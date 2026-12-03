"""Voz da Sexta-feira: Kokoro (pf_dora), offline, tocando via PipeWire/PulseAudio.

Uso como módulo:
    from tts import Voz
    voz = Voz()
    voz.falar("Boa tarde, João! Estou pronta para ajudar.")

Uso na linha de comando:
    python src/tts.py "texto a falar"
"""
import subprocess
import sys

import numpy as np
from kokoro import KPipeline

TAXA = 24000
VOZ = "pf_dora"
VELOCIDADE = 1.1


class Voz:
    def __init__(self, voz: str = VOZ, velocidade: float = VELOCIDADE):
        self.voz = voz
        self.velocidade = velocidade
        self.pipe = KPipeline(lang_code="p")  # p = português do Brasil

    def falar(self, texto: str) -> None:
        """Gera e toca frase por frase: a primeira toca enquanto a próxima é gerada."""
        player = subprocess.Popen(
            ["paplay", "--raw", f"--rate={TAXA}", "--channels=1", "--format=s16le"],
            stdin=subprocess.PIPE)
        try:
            for _, _, audio in self.pipe(texto, voice=self.voz, speed=self.velocidade):
                pcm = (np.clip(np.asarray(audio), -1, 1) * 32767).astype(np.int16)
                player.stdin.write(pcm.tobytes())
                player.stdin.flush()
        finally:
            player.stdin.close()
            player.wait()


if __name__ == "__main__":
    texto = " ".join(sys.argv[1:]) or "Olá! Eu sou a Sexta-feira, pronta para ajudar."
    Voz().falar(texto)
