"""Captura de áudio do microfone."""
import sounddevice as sd
import numpy as np

SAMPLE_RATE = 16000  # 16 kHz, mono: padrão para Whisper e wake word


def listar_entradas():
    """Retorna lista de (indice, nome) dos dispositivos com entrada de áudio."""
    return [
        (i, d["name"])
        for i, d in enumerate(sd.query_devices())
        if d["max_input_channels"] > 0
    ]


def gravar(segundos=3.0, dispositivo=None, sample_rate=SAMPLE_RATE):
    """Grava `segundos` de áudio mono e devolve um array int16."""
    buf = sd.rec(
        int(segundos * sample_rate),
        samplerate=sample_rate,
        channels=1,
        dtype="int16",
        device=dispositivo,
    )
    sd.wait()
    return buf[:, 0]


def nivel_rms(audio):
    """Volume RMS do trecho (0 a 32767), útil para checar se há sinal."""
    return float(np.sqrt(np.mean(audio.astype(np.float64) ** 2)))
