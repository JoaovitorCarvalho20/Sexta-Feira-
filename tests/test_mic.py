"""Grava 3 segundos do microfone e salva em tmp/teste.wav."""
import sys
import wave
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from src.audio_io import SAMPLE_RATE, gravar, listar_entradas, nivel_rms

print("Dispositivos de entrada:")
for i, nome in listar_entradas():
    print(f"  [{i}] {nome}")

print("\nFale agora por 3 segundos...")
audio = gravar(3.0)
print(f"Nível RMS: {nivel_rms(audio):.0f} (perto de 0 = sem sinal)")

saida = Path(__file__).resolve().parent.parent / "tmp" / "teste.wav"
saida.parent.mkdir(exist_ok=True)
with wave.open(str(saida), "wb") as w:
    w.setnchannels(1)
    w.setsampwidth(2)
    w.setframerate(SAMPLE_RATE)
    w.writeframes(audio.tobytes())
print(f"Salvo em {saida}")
