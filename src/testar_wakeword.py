"""Teste ao vivo do modelo "Sexta-feira" com o microfone (via PipeWire/PulseAudio).

Uso (no venv .venv-wakeword):
    python src/testar_wakeword.py [modelo.onnx] [limiar] [fonte]

Mostra uma barra com a pontuação em tempo real e conta as detecções.
Ctrl+C encerra e mostra o resumo. Lê o microfone com `parecord`, sem PortAudio.
"""
import subprocess
import sys
import time
from pathlib import Path

import numpy as np
from openwakeword.model import Model

RAIZ = Path(__file__).resolve().parent.parent
MODELO = Path(sys.argv[1]) if len(sys.argv) > 1 else RAIZ / "modelo_sexta/run1/sexta_feira.onnx"
LIMIAR = float(sys.argv[2]) if len(sys.argv) > 2 else 0.5
FONTE = sys.argv[3] if len(sys.argv) > 3 else None  # None = microfone padrão
BLOCO = 1280  # 80 ms a 16 kHz
LARGURA = 30
REFRATARIO = 1.5  # segundos sem contar nova detecção


def main():
    modelo = Model(wakeword_models=[str(MODELO)], inference_framework="onnx")
    nome = next(iter(modelo.models))
    cmd = ["parecord", "--raw", "--rate=16000", "--channels=1", "--format=s16le",
           "--latency-msec=40"]
    if FONTE:
        cmd.append(f"--device={FONTE}")
    proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)

    print(f"Modelo: {MODELO.name} | limiar: {LIMIAR} | fonte: {FONTE or 'padrão'}")
    print("🔴 GRAVANDO. Fale 'Sexta-feira'. Ctrl+C para encerrar.\n")
    print("  pontuação do modelo            volume do mic")
    deteccoes, pico, ultima = 0, 0.0, 0.0
    try:
        while True:
            dados = proc.stdout.read(BLOCO * 2)
            if len(dados) < BLOCO * 2:
                print("\nSem áudio do microfone (parecord parou).")
                break
            audio = np.frombuffer(dados, dtype=np.int16)
            nivel = float(np.sqrt(np.mean(audio.astype(np.float32) ** 2)))
            score = float(modelo.predict(audio)[nome])
            pico = max(pico, score)
            cheio = int(min(score, 1.0) * LARGURA)
            barra = "█" * cheio + "░" * (LARGURA - cheio)
            vol = int(min(nivel / 3000, 1.0) * 15)
            vbarra = "▮" * vol + "▯" * (15 - vol)
            agora = time.time()
            if score >= LIMIAR and agora - ultima > REFRATARIO:
                deteccoes += 1
                ultima = agora
                print(f"\r[{barra}] {score:4.2f}  >>> DETECTOU! (#{deteccoes})          ")
            else:
                print(f"\r🔴 [{barra}] {score:4.2f}  🎙 {vbarra} {int(nivel):5d}", end="", flush=True)
    except KeyboardInterrupt:
        pass
    finally:
        proc.terminate()
    print(f"\n\nResumo: {deteccoes} detecções, pico {pico:.2f}")


if __name__ == "__main__":
    main()
