# Sexta-feira: decisões, passos e tecnologias (Fase 1)

Registro do desenvolvimento da Fase 1 (assistente de voz no PC, Pop!_OS), de 27/11/2026. Contexto e personalidade estão no `CLAUDE.md`; o roteiro original está no `PLANO_FASE_1.md`.

## Visão geral do fluxo

```
microfone ─► wake word "Sexta-feira" ─► apito ─► grava a fala até o silêncio
          ─► Whisper (texto) ─► Ollama (resposta) ─► Kokoro (voz) ─► alto-falante
          └─► após responder, escuta 6 s sem precisar do nome (conversa seguida)
```

Entrada única: `main.py`. Dizer "tchau" encerra a sessão.

## Tecnologias usadas

| Etapa | Tecnologia | Detalhe |
|---|---|---|
| Captura de áudio | `parecord` / `paplay` (PipeWire) | Sem PortAudio. 16 kHz, mono, 16 bits |
| Wake word | openWakeWord 0.6.0 (ONNX) | Modelo próprio treinado para "Sexta-feira" |
| Transcrição | faster-whisper 1.2.1, modelo `small` | CPU, int8, idioma `pt`, ~1,5 s por frase |
| Cérebro | Ollama local, `qwen2.5:7b` | Só CPU (`num_gpu=0`). Alternativa rápida: `qwen2.5:3b` |
| Voz | Kokoro 0.9.4, voz `pf_dora`, velocidade 1,1 | Offline, feminina, ~1 s por frase |
| Ambiente | Python 3.12 em `.venv-wakeword` | Também usa `uv` para instalar pacotes |

## Estrutura do projeto

| Arquivo | Função |
|---|---|
| `main.py` | Loop principal ligando todas as etapas |
| `src/captura.py` | Espera a voz, grava e para no silêncio; mostra o volume ao vivo |
| `src/stt.py` | Transcritor Whisper (aceita WAV ou array de áudio) |
| `src/brain.py` | Conversa com o Ollama: personalidade, exemplos, histórico, hora atual |
| `src/tts.py` | Fala com o Kokoro, tocando frase a frase |
| `src/testar_wakeword.py` | Teste ao vivo do wake word com barra de pontuação |
| `src/gerar_clipes.py` | Gera os clipes sintéticos para treinar o wake word |
| `docs/validacao.md` | Resultados medidos e tabela da sessão de 15 min (Passo 7) |

Pastas ignoradas pelo git: `.venv*`, `third_party/`, `voices/`, `training_data/`, `modelo_sexta/`, `tmp/`.

## Decisões e motivos

1. **Wake word próprio com openWakeWord, em vez de Porcupine.** O plano previa o Porcupine como plano B. O treino funcionou, então ficamos com openWakeWord (gratuito, offline).
   - Clipes sintéticos pt_BR: 4 vozes Piper (masculinas) + Kokoro `pf_dora` (feminina), via `gerar_clipes.py`.
   - Config em `modelo_sexta/run1_config.yml`: 2703 positivos, `dnn` com `layer_size 32`, 20000 passos (CPU).
   - Dados de ruído: AudioSet, FMA e respostas de sala MIT; falsos positivos validados com ACAV100M.
   - A conversão para TFLite falhou (`onnx_tf` ausente). Não é necessária no PC, usamos o `.onnx`.
2. **Limiar do wake word 0,4.** Com 0,5 detectou só 5 de mais de 10 falas. Com 0,3, 10 em 10 (pontuações de 0,47 a 0,86). O 0,4 dá margem e protege de falsos positivos.
3. **Gravação por silêncio, não por tempo fixo.** Gravar 6 s fixos perdia o começo da fala (a gravação abre com atraso). O `captura.py` espera a voz, guarda 0,5 s antes dela e para após 1,2 s de silêncio. Fala até 15 s, espera até 10 s.
4. **WAV lido pelo próprio código.** O `av` 19 é incompatível com o faster-whisper 1.2.1 ao abrir arquivos; o `stt.py` lê o WAV com `wave` + `numpy`.
5. **Ollama local como base**, porque ainda não há chave da API Anthropic. Hoje ele é o último recurso da cadeia de provedores (ver decisão 10).
6. **Personalidade com exemplos de conversa, não só instruções.** Modelos pequenos copiavam o exemplo do prompt ou respondiam de forma genérica. Cinco diálogos de exemplo (em situações variadas) deram o tom caloroso e franco do `CLAUDE.md`. O prompt também exige não inventar fatos e escrever sem abreviações, e recebe a data e hora atuais a cada pergunta.
7. **Voz: Kokoro `pf_dora`.** As 4 vozes pt_BR do Piper são masculinas; a Dora é a única feminina em português e foi a escolhida pelo João.
8. **`qwen2.5:7b` só na CPU para o protótipo.** O 3B é rápido (1 a 4 s, cabe na GPU), mas erra fatos e o português. O 7B acerta mais e foi aceito como "bom para um protótipo". Ver o problema da GPU abaixo.
9. **Conversa seguida.** Depois de responder, o assistente escuta 6 s sem precisar do nome. Sem fala, volta a esperar "Sexta-feira".
10. **Troca automática de modelo entre APIs gratuitas (03/12/2026).** O `Cerebro._gerar` percorre, em ordem, Groq, Gemini e OpenRouter (só os que tiverem chave) e cai no Ollama local se todos falharem.
    - Todos usam o formato compatível com OpenAI (`_gerar_nuvem`); o Ollama continua em `_gerar_ollama`.
    - Provedor com HTTP 429 (cota) fica em pausa por 15 min (ou o `Retry-After`, até 1 h); chave inválida ou falha de rede, 2 min. Timeout da nuvem: 25 s.
    - Chaves em variáveis de ambiente ou no `.env` da raiz (modelo em `.env.exemplo`, já no `.gitignore`). Modelos padrão trocáveis com `GROQ_MODEL`, `GEMINI_MODEL` e `OPENROUTER_MODEL`; os nomes padrão não foram verificados online e podem estar defasados.
    - O log do `main.py` mostra quem respondeu, por exemplo `groq:llama-3.3-70b-versatile`.
    - Privacidade: com chave configurada, a fala transcrita e o histórico vão para serviços externos. Sem chave, nada sai do computador.
    - Testado só com provedores simulados; falta testar com chaves reais.

## Problemas encontrados e soluções

| Problema | Causa | Solução |
|---|---|---|
| `.venv` sem pip | Venv criado sem pip | Instalar com `uv pip install --python` |
| Whisper vazio / só uma palavra | Gravação de tempo fixo perdia a fala | `captura.py` (grava até o silêncio) |
| WAV inválido do `parecord` | `timeout` interrompia e o cabeçalho ficava incompleto | Passar áudio em memória, ou corrigir com `ffmpeg` |
| Áudio estourando (pico 1,00) | Microfone em 90% | Microfone em 75% (era 58% no início) |
| Modelo respondendo com fato errado | 3B tem pouco conhecimento | `qwen2.5:7b`; solução definitiva é a API |
| Ollama HTTP 500 no 7B | Segfault do runner ao mandar 15/29 camadas para a GTX 960 (4 GB) | `num_gpu=0` (só CPU), já padrão no `main.py` |
| Mensagem "Ollama desligado" enganosa | Capturava qualquer erro | Agora o log mostra o erro real |

## Particularidades do ambiente

- O terminal do Claude Code roda no sandbox Flatpak do VS Code: não enxerga `ollama`, `nvidia-smi`, `systemctl` nem `journalctl`. Comandos desses programas devem ser rodados no terminal normal do Pop!_OS.
- Hardware: 12 núcleos, 15 GB de RAM, GPU NVIDIA GTX 960 (4 GB). Saída de áudio padrão: Fuxi H3 (USB).

## Pendências

- Passo 7: sessão de 15 minutos de uso real, preenchendo `docs/validacao.md`.
- Criar chaves gratuitas (Groq, Gemini, OpenRouter), preencher o `.env` e testar a troca automática com APIs reais; confirmar os nomes dos modelos padrão.
- Chave da API Anthropic (opcional): seria mais um provedor na cadeia de `brain.py`.
- A pergunta dita antes do apito pode perder o começo.
- Decisão sobre a Fase 2 (ESP32) depois da validação.
