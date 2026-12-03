# Plano de implementação: Fase 1 (Sexta-feira no PC)

Contexto completo em CLAUDE.md. Sistema: Pop!_OS. Objetivo: validar no computador o fluxo completo de voz (ouvir "Sexta-feira", transcrever, responder e falar), antes de comprar a ESP32.

Regra de trabalho: execute um passo por vez e pare nos checkpoints para o João confirmar o resultado antes de seguir.

## Passo 0: Preparação do ambiente
1. Verificar Python 3.10 ou superior (`python3 --version`).
2. Instalar dependências do sistema para áudio e compilação: `sudo apt install python3-venv python3-pip portaudio19-dev ffmpeg`.
3. Criar ambiente virtual dentro da pasta do projeto: `python3 -m venv .venv` e ativar com `source .venv/bin/activate`.
4. Criar `.gitignore` ignorando `.venv/`, modelos baixados e arquivos de áudio temporários.

Checkpoint A: `python3 --version` e `python -c "import sys; print(sys.prefix)"` mostrando o `.venv`.

## Passo 1: Captura do microfone
1. Instalar `sounddevice` e `numpy`.
2. Criar `src/audio_io.py` com funções para listar dispositivos de entrada e gravar um trecho de 3 segundos em um buffer.
3. Criar `tests/test_mic.py` (ou script simples) que grava 3 segundos e salva em `tmp/teste.wav`.

Checkpoint B: o João ouve o `teste.wav` e confirma que a voz está clara. Se não houver dispositivo, verificar o PipeWire (`pactl list short sources`).

## Passo 2: Detecção da palavra "Sexta-feira"
1. Instalar `openwakeword`. Testar primeiro com um modelo pré-treinado para validar o fluxo de áudio.
2. Criar `src/wake_word.py`: recebe o áudio em blocos de 80 ms e retorna verdadeiro quando a pontuação passa do limiar.
3. Para a palavra personalizada "Sexta-feira", treinar um modelo com o pipeline do openWakeWord (ou usar o Porcupine, que aceita palavras personalizadas pelo console da Picovoice, se o treino for difícil). Guardar o modelo em `models/`.
4. Ajustar o limiar de detecção testando falsos positivos (falar outras palavras) e falsos negativos (falar "Sexta-feira" de longe e baixo).

Checkpoint C: o João fala "Sexta-feira" dez vezes e o sistema detecta pelo menos nove, sem disparar em frases comuns.

## Passo 3: Transcrição com Whisper
1. Instalar `faster-whisper` (mais rápido que o Whisper original e roda bem em CPU).
2. Criar `src/stt.py`: recebe um trecho de áudio e retorna o texto em português, com o modelo `small` ou `medium`.
3. Testar com um `.wav` gravado pelo João.

Checkpoint D: a transcrição do trecho gravado sai correta em português e em tempo aceitável (até poucos segundos).

## Passo 4: Cérebro da Sexta-feira
1. Instalar `anthropic` e carregar a chave da API por variável de ambiente (`ANTHROPIC_API_KEY`), nunca escrita no código.
2. Criar `src/brain.py`: monta a conversa com o prompt de sistema da personalidade (o mesmo do CLAUDE.md) e mantém o histórico recente da sessão.
3. Garantir que a resposta venha em texto corrido, sem listas nem formatação, porque ela será falada.
4. Limitar o tamanho da resposta para que a fala não fique longa.

Checkpoint E: o João digita uma pergunta de teste no terminal e a resposta vem curta, em português, no tom da Sexta-feira.

## Passo 5: Voz de resposta com Piper
1. Instalar `piper-tts` e baixar uma voz pt_BR (por exemplo, uma das vozes `pt_BR` disponíveis no repositório do Piper).
2. Criar `src/tts.py`: converte texto em áudio WAV e toca pelo alto-falante com `sounddevice`.
3. Testar a fala com uma frase de exemplo.

Checkpoint F: o João ouve a voz falando uma frase e confirma que soa natural o suficiente.

## Passo 6: Loop principal
1. Criar `main.py` ligando os módulos: escutar, detectar "Sexta-feira", gravar a fala até o silêncio, transcrever, responder e falar.
2. Adicionar uma palavra de saída (por exemplo, "Sexta-feira, tchau") para encerrar a sessão.
3. Logar no terminal cada etapa (detectou, transcreveu, respondeu) para facilitar o diagnóstico.

Checkpoint G: teste de ponta a ponta. O João fala "Sexta-feira, que horas são?" e ouve a resposta falada. Repetir cinco vezes e anotar falhas.

## Passo 7: Validação e registro
1. Rodar uma sessão de 15 minutos de uso real e anotar: detecções erradas, transcrições ruins, latência total e respostas fora do tom.
2. Criar `docs/validacao.md` com os resultados e os ajustes feitos.
3. Decidir, com base nos resultados, se a Fase 2 (ESP32) segue como planejada.

## Fora do escopo da Fase 1
- Hardware ESP32, caixa 3D e tela.
- Integração com a Alexa.
- Automações de casa ou de trabalho.
