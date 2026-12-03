# Validação da Fase 1

Preencher durante a sessão de 15 minutos de uso real (Passo 7 do plano).

## Resultados já medidos (27/11/2026)
- Wake word "Sexta-feira" (modelo próprio, limiar 0,4): 10 detecções em 10 falas, sem falso positivo nas frases normais.
- Whisper `small` (CPU, int8): transcreve em ~1,5 s; erros pontuais ("toque" virou "tocar").
- Voz: Kokoro `pf_dora`, velocidade 1,1, ~1 s para gerar uma frase.
- Cérebro: Ollama local. `qwen2.5:3b` (GPU) responde em 1 a 4 s, mas erra fatos e o português. `qwen2.5:7b` (só CPU, `num_gpu=0`) foi aceito para o protótipo.
- Latência total (fala até voz): cerca de 5 a 8 s com o 3B.

## Problemas conhecidos
- GTX 960 (4 GB): o 7B com camadas parciais na GPU dá segfault no Ollama. Usar `num_gpu=0`.
- Modelos pequenos inventam fatos. A solução definitiva é a API da Anthropic (falta a chave).
- A pergunta logo depois do nome pode perder o início se for dita antes do apito.

## Sessão de 15 minutos
| Item | Anotação |
|---|---|
| Detecções erradas | |
| Transcrições ruins | |
| Latência total (típica) | |
| Respostas fora do tom | |

## Decisão sobre a Fase 2 (ESP32)
(preencher depois da sessão)
