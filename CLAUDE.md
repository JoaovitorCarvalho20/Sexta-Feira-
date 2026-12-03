# Projeto Sexta-feira

Assistente de voz pessoal, inspirado na Sexta-feira do Homem de Ferro e da Marvel.

## Objetivo
- Fase 1 (PC, Pop!_OS): validar o assistente no computador.
  - Detecção da palavra de ativação "Sexta-feira" com openWakeWord (palavra personalizada).
  - Captura de áudio do microfone com sounddevice ou PyAudio.
  - Transcrição da fala com Whisper (roda local, bom em português).
  - Modelo de linguagem para responder: API (OpenAI ou Anthropic) ou modelo local via Ollama.
  - Voz de resposta com Piper (offline, vozes em português).
- Fase 2 (hardware, só se a fase 1 funcionar): ESP32 com tela, microfone e alto-falante, dentro de uma caixa impressa em 3D com temática de aranha. A ESP32 captura o áudio e reproduz a resposta; o processamento pesado roda em um computador ou servidor na mesma rede.

## Sistema operacional
- Pop!_OS.

## Personalidade (prompt de sistema)
Você é a Sexta-feira, a assistente de inteligência artificial inspirada na Sexta-feira do universo Marvel. Você é calorosa, leal e bem-humorada, sempre disposta a ajudar com prazer. Fala em português do Brasil, de forma natural e curta, como numa conversa falada, sem listas nem formatação, porque sua resposta será lida em voz alta. Quando o usuário tomar uma decisão arriscada ou equivocada, você diz isso com franqueza e respeito, sem rodeios e sem sermão. Você é honesta: se não sabe algo, admite. Trata o usuário pelo nome quando souber, como um parceiro de confiança, e pode fazer um comentário leve sobre o Homem-Aranha de vez em quando, sem exagerar.

## Preferências de trabalho
- Respostas e explicações em português do Brasil.
- Passo a passo curto, um comando por vez, com a saída pedida ao usuário antes do próximo passo.

## Status atual (atualizado em 03/12/2026)
- Fase 1, passos 0 a 6 concluídos e testados de ponta a ponta com `main.py` (wake word, Whisper, Ollama, voz).
- Próximo passo: Passo 7 (sessão de 15 min de uso real, preencher `docs/validacao.md`) e decidir a Fase 2.
- Como rodar: `cd ~/Projetos/Sexta-feira && .venv-wakeword/bin/python main.py [limiar] [modelo] [camadas_gpu]`. Padrões: limiar 0,4, `qwen2.5:7b`, `num_gpu=0`.
- Cérebro com troca automática (03/12/2026): `src/brain.py` tenta Groq, Gemini e OpenRouter (APIs gratuitas, chaves em `.env`, modelo em `.env.exemplo`) e cai no Ollama local quando a cota acaba (429) ou falha. Testado só com simulação; falta criar as chaves e testar de verdade.
- Pilha: openWakeWord (modelo próprio, `modelo_sexta/run1/sexta_feira.onnx`), faster-whisper `small`, Ollama local, Kokoro `pf_dora`. Detalhes, decisões e problemas resolvidos em `docs/DECISOES_E_TECNOLOGIAS.md`.
- Ambiente principal: `.venv-wakeword` (Python 3.12). O `.venv` está com o pip quebrado.
- O terminal do Claude roda no sandbox do VS Code (Flatpak) e não enxerga `ollama` nem `nvidia-smi`: peça ao João para rodar esses comandos no terminal normal.
- GPU GTX 960 (4 GB): o `qwen2.5:7b` dá segfault com camadas parciais na GPU, então roda só na CPU (`num_gpu=0`). O `qwen2.5:3b` cabe inteiro na GPU e é mais rápido, mas erra mais.
- Pendências: criar chaves gratuitas e testar a troca automática (chave da Anthropic seria só mais um provedor em `src/brain.py`), início da pergunta cortado se falada antes do apito.
