# Sexta-feira

Assistente de voz pessoal em português do Brasil, inspirada na Sexta-feira do Homem de Ferro. Roda no PC (testado no Pop!_OS) e é a Fase 1 de um projeto maior: uma caixa 3D com ESP32 (Fase 2).

## Como funciona

```
microfone ─► wake word "Sexta-feira" ─► grava a fala até o silêncio
          ─► Whisper (texto) ─► LLM (resposta) ─► Kokoro (voz) ─► alto-falante
```

- **Wake word:** openWakeWord com modelo próprio treinado para "Sexta-feira" (também no Hugging Face, ver `hf_modelo/`).
- **Transcrição:** faster-whisper, modelo `small`, local.
- **Cérebro:** tenta APIs gratuitas em ordem (Groq, Gemini, OpenRouter) e, quando a cota acaba ou algo falha, troca sozinho para a próxima. O último recurso é um modelo local via Ollama (`qwen2.5`).
- **Voz:** Kokoro, voz `pf_dora`, offline.

## Como rodar

```bash
python -m venv .venv-wakeword && source .venv-wakeword/bin/activate
# instale as dependências usadas em src/ (openwakeword, faster-whisper, kokoro, numpy)
cp .env.exemplo .env      # preencha as chaves gratuitas que tiver (opcional)
python main.py [limiar] [modelo_ollama] [camadas_gpu]
```

Padrões: limiar 0,4, `qwen2.5:7b`, `num_gpu=0`. Sem nenhuma chave, tudo roda local com o Ollama. Com chave, a fala transcrita vai para o serviço escolhido.

O modelo de wake word (`sexta_feira.onnx` e `sexta_feira.onnx.data`) precisa estar em `modelo_sexta/run1/`; baixe-o do Hugging Face ou use o de `hf_modelo/`.

## Documentação

- `docs/DECISOES_E_TECNOLOGIAS.md`: decisões, problemas encontrados e soluções.
- `docs/validacao.md`: resultados medidos.
- `PLANO_FASE_1.md`: roteiro original.

## Licença

MIT (veja `LICENSE`). Os modelos e bibliotecas de terceiros mantêm suas próprias licenças.
