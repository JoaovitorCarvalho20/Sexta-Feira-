---
license: mit
language:
- pt
library_name: openwakeword
tags:
- wake-word
- keyword-spotting
- openwakeword
- onnx
- portuguese
---

# Sexta-feira: modelo de palavra de ativação

Modelo do [openWakeWord](https://github.com/dscripka/openWakeWord) que detecta a frase **"Sexta-feira"** em português do Brasil. Faz parte do assistente de voz [Sexta-Feira-](https://github.com/JoaovitorCarvalho20/Sexta-Feira-).

## Arquivos

- `sexta_feira.onnx` e `sexta_feira.onnx.data`: o modelo. Os dois precisam ficar na mesma pasta.

## Uso

```python
from openwakeword.model import Model

modelo = Model(wakeword_models=["sexta_feira.onnx"], inference_framework="onnx")
# alimente com blocos de áudio de 16 kHz, mono, 16 bits (ex.: 1280 amostras)
pontuacoes = modelo.predict(bloco_de_audio)
if pontuacoes["sexta_feira"] > 0.4:
    print("Sexta-feira detectada")
```

Limiar recomendado: **0,4**. Nos testes ao vivo, com 0,5 detectou só 5 de mais de 10 falas; com 0,3, 10 em 10 (pontuações de 0,47 a 0,86).

## Treino

- Treinado com o pipeline de treino do openWakeWord, na CPU.
- Exemplos positivos sintéticos: 2703 clipes em pt-BR, gerados com 4 vozes do Piper (masculinas) e a voz `pf_dora` do Kokoro (feminina).
- Rede `dnn`, `layer_size` 32, 20000 passos.
- Ruído e reverberação: AudioSet, FMA e respostas de sala do MIT. Falsos positivos validados com features do ACAV100M.

## Limitações

- Os positivos são só voz sintética; a validação com fala real foi feita por uma única pessoa, em um único microfone e ambiente.
- Não há medição formal de taxa de falsos positivos por hora.
- Pode falhar com sotaques, ruído forte ou voz distante.
