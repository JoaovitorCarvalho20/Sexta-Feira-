"""Gera clipes sintéticos pt_BR para treinar o wake word "Sexta-feira".

Uso (no venv .venv-wakeword):
    python src/gerar_clipes.py <pasta_saida> <n_pos_train> <n_pos_val> <n_neg_train> <n_neg_val>

Cria, dentro de <pasta_saida>/sexta_feira/:
    positive_train, positive_test, negative_train, negative_test
Fontes de voz: 4 vozes Piper pt_BR (masculinas) + Kokoro pf_dora (feminina).
"""
import os
import random
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np
import scipy.io.wavfile
import scipy.signal

RAIZ = Path(__file__).resolve().parent.parent
VOZES_PIPER = sorted((RAIZ / "voices").glob("pt_BR-*.onnx"))
PIPER_PATH = RAIZ / "third_party" / "piper-sample-generator"
SR = 16000

POSITIVOS = ["Sexta-feira.", "Sexta-feira!", "Sexta feira.", "Sexta-feira?"]

# Frases parecidas (ou comuns na fala) que NÃO devem ativar o modelo.
NEGATIVOS = [
    "sexta", "feira", "sesta", "cesta", "festa", "sexto", "texto", "sexy",
    "quinta-feira", "quarta-feira", "terça-feira", "segunda-feira",
    "sábado", "domingo", "freira", "fileira", "faxineira", "primeira",
    "sexta-feira treze", "feira livre", "sexta-feira santa", "boa sexta",
    "esta feira", "sexta cheira", "estreita feira", "bom dia", "boa noite",
    "que horas são", "me ajuda", "obrigado", "pode ligar a luz",
    "toca uma música", "qual é a previsão do tempo", "oi tudo bem",
    "quinta feira", "quarta feira", "festa de sexta", "cesta de feira",
]


def piper(texto, n, destino, modelos, rng):
    """Gera n clipes com Piper variando voz, velocidade e ruído. Devolve nº gerado."""
    gerados = 0
    base, resto = divmod(n, len(modelos))
    for i, modelo in enumerate(modelos):
        qtd = base + (1 if i < resto else 0)
        if qtd == 0:
            continue
        with tempfile.TemporaryDirectory() as tmp:
            cmd = [
                sys.executable, "-m", "piper_sample_generator", texto,
                "--model", str(modelo), "--max-samples", str(qtd),
                "--output-dir", tmp,
                "--length-scales", *[f"{x:.2f}" for x in (0.8, 0.9, 1.0, 1.1, 1.25)],
                "--noise-scales", "0.5", "0.667", "0.85",
                "--noise-scale-ws", "0.6", "0.8", "1.0",
            ]
            env = {**os.environ, "PYTHONPATH": str(PIPER_PATH)}
            subprocess.run(cmd, env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            for f in Path(tmp).glob("*.wav"):
                novo = destino / f"{modelo.stem}_{rng.getrandbits(40):x}.wav"
                sr, dados = scipy.io.wavfile.read(f)
                if sr != SR:
                    dados = (scipy.signal.resample_poly(dados.astype(np.float32), SR, sr)).astype(np.int16)
                scipy.io.wavfile.write(novo, SR, dados)
                gerados += 1
    return gerados


_kokoro = None


def kokoro(texto, n, destino, rng):
    """Gera n clipes com a voz feminina pf_dora variando a velocidade."""
    global _kokoro
    if _kokoro is None:
        from kokoro import KPipeline
        _kokoro = KPipeline(lang_code="p", device="cpu")
    for _ in range(n):
        vel = rng.choice([0.8, 0.9, 1.0, 1.1, 1.2, 1.3])
        partes = [a for _, _, a in _kokoro(texto, voice="pf_dora", speed=vel)]
        if not partes:
            continue
        audio = np.concatenate([np.asarray(p) for p in partes]).astype(np.float32)
        audio = scipy.signal.resample_poly(audio, SR, 24000)
        pcm = (np.clip(audio, -1, 1) * 32767).astype(np.int16)
        scipy.io.wavfile.write(destino / f"kokoro_dora_{rng.getrandbits(40):x}.wav", SR, pcm)


def preencher(pasta, textos, total, rng, kokoro_frac=0.3):
    pasta.mkdir(parents=True, exist_ok=True)
    existentes = len(list(pasta.glob("*.wav")))
    faltam = total - existentes
    if faltam <= 0:
        print(f"{pasta.name}: já tem {existentes}")
        return
    n_kok = int(faltam * kokoro_frac)
    n_pip = faltam - n_kok
    # distribui igualmente entre os textos
    for i, t in enumerate(textos):
        quota_pip = n_pip // len(textos) + (1 if i < n_pip % len(textos) else 0)
        quota_kok = n_kok // len(textos) + (1 if i < n_kok % len(textos) else 0)
        if quota_pip:
            piper(t, quota_pip, pasta, VOZES_PIPER, rng)
        if quota_kok:
            kokoro(t, quota_kok, pasta, rng)
    print(f"{pasta.name}: {len(list(pasta.glob('*.wav')))} clipes", flush=True)


if __name__ == "__main__":
    saida = Path(sys.argv[1]) / "sexta_feira"
    n_pt, n_pv, n_nt, n_nv = map(int, sys.argv[2:6])
    rng = random.Random(42)
    preencher(saida / "positive_train", POSITIVOS, n_pt, rng)
    preencher(saida / "positive_test", POSITIVOS, n_pv, rng)
    preencher(saida / "negative_train", NEGATIVOS, n_nt, rng)
    preencher(saida / "negative_test", NEGATIVOS, n_nv, rng)
