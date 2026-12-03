"""Captura uma fala do microfone: espera a voz, grava e para no silêncio.

Uso como módulo:
    from captura import gravar_fala
    audio = gravar_fala()          # np.float32 mono 16 kHz, pronto para o Whisper

Uso na linha de comando (grava, transcreve e mostra o texto):
    python src/captura.py
"""
import subprocess
import sys
from pathlib import Path

import numpy as np

TAXA = 16000
BLOCO = 1600            # 100 ms
LIMIAR_VOZ = 500        # RMS (int16) acima disso conta como voz
SILENCIO_FIM = 1.2      # segundos de silêncio para encerrar
ESPERA_MAX = 10.0       # segundos esperando alguém falar
FALA_MAX = 15.0         # duração máxima da fala
PRE_ROLL = 0.5          # segundos guardados antes da voz começar


def _barra(nivel: float, largura: int = 20) -> str:
    n = int(min(nivel / 4000, 1.0) * largura)
    return "▮" * n + "▯" * (largura - n)


def gravar_fala(mostrar: bool = True, espera: float = ESPERA_MAX) -> np.ndarray | None:
    cmd = ["parecord", "--raw", f"--rate={TAXA}", "--channels=1",
           "--format=s16le", "--latency-msec=40"]
    proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
    blocos, pre = [], []
    falando, silencio, t = False, 0.0, 0.0
    try:
        while True:
            dados = proc.stdout.read(BLOCO * 2)
            if len(dados) < BLOCO * 2:
                break
            bloco = np.frombuffer(dados, dtype=np.int16)
            nivel = float(np.sqrt(np.mean(bloco.astype(np.float32) ** 2)))
            t += BLOCO / TAXA
            if not falando:
                pre.append(bloco)
                pre = pre[-int(PRE_ROLL * TAXA / BLOCO):]
                if mostrar:
                    print(f"\r🔴 esperando voz... 🎙 {_barra(nivel)} {int(nivel):5d}   ",
                          end="", flush=True)
                if nivel > LIMIAR_VOZ:
                    falando, blocos, t = True, list(pre), 0.0
                elif t > espera:
                    break
            else:
                blocos.append(bloco)
                silencio = 0.0 if nivel > LIMIAR_VOZ else silencio + BLOCO / TAXA
                if mostrar:
                    print(f"\r🟢 gravando fala...  🎙 {_barra(nivel)} {int(nivel):5d}   ",
                          end="", flush=True)
                if silencio >= SILENCIO_FIM or t > FALA_MAX:
                    break
    finally:
        proc.terminate()
    if mostrar:
        print()
    if not blocos:
        return None
    return np.concatenate(blocos).astype(np.float32) / 32768.0


if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).parent))
    from stt import Transcritor
    t = Transcritor()
    print("Fale quando quiser (espera até 10 s).")
    audio = gravar_fala()
    if audio is None:
        print("Não ouvi ninguém falar.")
    else:
        print(f"Gravei {len(audio) / TAXA:.1f}s, pico {float(abs(audio).max()):.2f}")
        print("Texto:", t.transcrever(audio))
