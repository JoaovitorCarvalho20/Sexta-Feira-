"""Cérebro da Sexta-feira: conversa com um modelo local via Ollama.

Uso como módulo:
    from brain import Cerebro
    c = Cerebro()
    print(c.responder("Sexta-feira, tudo bem?"))

Uso na linha de comando (conversa digitada, Ctrl+D ou 'sair' encerra):
    python src/brain.py [modelo]

Provedores: o Cerebro tenta, em ordem, as APIs gratuitas que tiverem chave
configurada (GROQ_API_KEY, GEMINI_API_KEY, OPENROUTER_API_KEY, no ambiente ou em
um arquivo `.env` na raiz do projeto). Se uma esgotar a cota (HTTP 429), recusar a
chave ou falhar, ele passa para a próxima, e o Ollama local é o último recurso.
Modelos podem ser trocados com GROQ_MODEL, GEMINI_MODEL e OPENROUTER_MODEL.
"""
import json
import os
import re
import sys
import time
import urllib.error
import urllib.request
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

DIAS = ["segunda-feira", "terça-feira", "quarta-feira", "quinta-feira",
        "sexta-feira", "sábado", "domingo"]

URL = "http://localhost:11434/api/chat"
MODELO_PADRAO = "qwen2.5:3b"
MAX_TURNOS = 6  # pares pergunta/resposta guardados no histórico

PROMPT_SISTEMA = (
    "Você é a Sexta-feira, a assistente de inteligência artificial inspirada na "
    "Sexta-feira do universo Marvel. Você é calorosa, leal e bem-humorada, sempre "
    "disposta a ajudar com prazer. Fala em português do Brasil, de forma natural e "
    "curta, como numa conversa falada, sem listas nem formatação, porque sua resposta "
    "será lida em voz alta. Quando o usuário tomar uma decisão arriscada ou "
    "equivocada, você diz isso com franqueza e respeito, sem rodeios e sem sermão. "
    "Você é honesta: se não sabe algo, admite. Trata o usuário pelo nome quando "
    "souber, como um parceiro de confiança, e pode fazer um comentário leve sobre o "
    "Homem-Aranha de vez em quando, sem exagerar. Responda sempre em no máximo duas "
    "ou três frases curtas. Você sabe a data e a hora atuais, informadas abaixo, e "
    "responde direto quando perguntarem."
    " Nunca dê respostas genéricas ou de manual: fale como uma amiga próxima, com "
    "opinião própria, calor e um toque de humor, e sempre cite algo específico do "
    "que o usuário disse. Nunca invente fatos: se não tiver certeza de um nome, "
    "data, lugar ou número, diga que não tem certeza em vez de chutar. Escreva "
    "sempre por extenso, sem abreviações como vc, tb ou pq, porque será falado."
)


EXEMPLOS = [
    ("Bom dia, Sexta-feira!",
     "Bom dia, João! Já estou de prontidão, pode mandar. Qual é o plano de hoje?"),
    ("Vou dirigir de madrugada depois de umas cervejas, tô bem.",
     "Opa, aí não, João. Cerveja e volante não combinam, e eu gosto demais de você "
     "para ver isso dar errado. Chama um carro de aplicativo que eu fico torcendo daqui."),
    ("Me conta uma curiosidade.",
     "Olha essa: o polvo tem três corações e sangue azul. Até o Homem-Aranha ia "
     "ficar com inveja de tanta habilidade. Quer outra?"),
    ("Tô cansado, não sei se estudo hoje.",
     "Cansaço é real, mas faz assim: estuda só vinte minutinhos e vê como se sente. "
     "Se ainda estiver ruim, descansa sem culpa. Combinado?"),
    ("Vou comprar um celular novo parcelado em vinte e quatro vezes.",
     "Vinte e quatro vezes, hein? Vai pagar o celular quase duas vezes até o fim. "
     "Vale esperar uma promoção ou juntar um pouco antes, o que acha?"),
]


def carregar_env() -> None:
    """Lê chaves de ../.env (formato CHAVE=valor) sem sobrescrever o ambiente."""
    arq = Path(__file__).resolve().parent.parent / ".env"
    if not arq.exists():
        return
    for linha in arq.read_text().splitlines():
        linha = linha.strip()
        if linha and not linha.startswith("#") and "=" in linha:
            k, v = linha.split("=", 1)
            os.environ.setdefault(k.strip(), v.strip().strip("\"'"))


carregar_env()

TIMEOUT_NUVEM = 25      # segundos; a fala não pode ficar esperando muito
ESPERA_COTA = 15 * 60   # segundos de pausa quando o provedor devolve 429
ESPERA_ERRO = 2 * 60    # pausa para chave inválida ou falha de rede


@dataclass
class Provedor:
    nome: str
    url: str
    modelo: str
    chave: str
    livre_em: float = 0.0  # instante (time.time) em que pode ser tentado de novo


def provedores_nuvem() -> list[Provedor]:
    """Provedores gratuitos compatíveis com a API da OpenAI, na ordem de preferência."""
    candidatos = [
        ("groq", "https://api.groq.com/openai/v1/chat/completions",
         os.environ.get("GROQ_MODEL", "llama-3.3-70b-versatile"), "GROQ_API_KEY"),
        ("gemini", "https://generativelanguage.googleapis.com/v1beta/openai/chat/completions",
         os.environ.get("GEMINI_MODEL", "gemini-2.0-flash"), "GEMINI_API_KEY"),
        ("openrouter", "https://openrouter.ai/api/v1/chat/completions",
         os.environ.get("OPENROUTER_MODEL", "meta-llama/llama-3.3-70b-instruct:free"),
         "OPENROUTER_API_KEY"),
    ]
    return [Provedor(n, u, m, os.environ[k]) for n, u, m, k in candidatos
            if os.environ.get(k)]


def exemplos_mensagens() -> list[dict]:
    msgs = []
    for pergunta, resposta in EXEMPLOS:
        msgs += [{"role": "user", "content": pergunta},
                 {"role": "assistant", "content": resposta}]
    return msgs


def agora_texto() -> str:
    n = datetime.now()
    return f" Agora é {DIAS[n.weekday()]}, {n:%d/%m/%Y}, {n:%H}h{n:%M}."


def limpar_para_fala(texto: str) -> str:
    """Remove marcações de formatação que não fazem sentido numa fala."""
    texto = re.sub(r"[*_`#>]+", "", texto)
    texto = re.sub(r"^\s*[-•]\s+", "", texto, flags=re.MULTILINE)
    texto = re.sub(r"\s*\n+\s*", " ", texto)
    return texto.strip()


class Cerebro:
    def __init__(self, modelo: str = MODELO_PADRAO, nome_usuario: str | None = None,
                 num_gpu: int | None = None, usar_nuvem: bool = True):
        self.modelo = modelo
        self.num_gpu = num_gpu  # camadas na GPU (0 = só CPU, None = automático)
        self.nuvem = provedores_nuvem() if usar_nuvem else []
        self.ultimo_provedor = ""  # quem respondeu por último (para o log)
        sistema = PROMPT_SISTEMA
        if nome_usuario:
            sistema += f" O nome do usuário é {nome_usuario}."
        self.sistema = sistema
        self.historico: list[dict] = []

    def _gerar_nuvem(self, p: Provedor, mensagens: list[dict]) -> str:
        corpo = json.dumps({"model": p.modelo, "messages": mensagens,
                            "max_tokens": 150, "temperature": 0.8}).encode()
        req = urllib.request.Request(p.url, corpo, {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {p.chave}",
            "User-Agent": "sexta-feira/1.0",
        })
        with urllib.request.urlopen(req, timeout=TIMEOUT_NUVEM) as r:
            return json.load(r)["choices"][0]["message"]["content"]

    def _gerar_ollama(self, mensagens: list[dict]) -> str:
        opcoes = {"num_predict": 150, "temperature": 0.8}
        if self.num_gpu is not None:
            opcoes["num_gpu"] = self.num_gpu
        corpo = json.dumps({
            "model": self.modelo,
            "messages": mensagens,
            "stream": False,
            "keep_alive": "30m",  # mantém o modelo na memória entre as falas
            "options": opcoes,
        }).encode()
        req = urllib.request.Request(URL, corpo, {"Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(req, timeout=180) as r:
                return json.load(r)["message"]["content"]
        except urllib.error.HTTPError as e:
            detalhe = e.read().decode(errors="replace")[:300]
            raise OSError(f"Ollama respondeu HTTP {e.code}: {detalhe}") from e

    def _gerar(self, mensagens: list[dict]) -> str:
        """Tenta cada provedor em ordem; quem falhou fica em pausa e é pulado."""
        agora = time.time()
        for p in self.nuvem:
            if p.livre_em > agora:
                continue
            try:
                texto = self._gerar_nuvem(p, mensagens)
                if texto and texto.strip():
                    self.ultimo_provedor = f"{p.nome}:{p.modelo}"
                    return texto
                p.livre_em = agora + ESPERA_ERRO
            except urllib.error.HTTPError as e:
                if e.code == 429:  # cota acabou
                    try:
                        espera = min(float(e.headers.get("Retry-After", "")), 3600)
                    except ValueError:
                        espera = ESPERA_COTA
                else:
                    espera = ESPERA_ERRO
                p.livre_em = agora + max(espera, 30)
                print(f"[cérebro] {p.nome} indisponível (HTTP {e.code}), "
                      f"trocando de modelo.", file=sys.stderr)
            except (OSError, KeyError, IndexError, ValueError) as e:
                p.livre_em = agora + ESPERA_ERRO
                print(f"[cérebro] {p.nome} falhou ({e}), trocando de modelo.",
                      file=sys.stderr)
        self.ultimo_provedor = f"ollama:{self.modelo}"
        return self._gerar_ollama(mensagens)

    def responder(self, texto: str) -> str:
        self.historico.append({"role": "user", "content": texto})
        self.historico = self.historico[-2 * MAX_TURNOS:]
        mensagens = ([{"role": "system", "content": self.sistema + agora_texto()}]
                     + exemplos_mensagens() + self.historico)
        resposta = limpar_para_fala(self._gerar(mensagens))
        self.historico.append({"role": "assistant", "content": resposta})
        return resposta


if __name__ == "__main__":
    import time

    c = Cerebro(sys.argv[1] if len(sys.argv) > 1 else MODELO_PADRAO)
    print("Converse com a Sexta-feira (digite 'sair' para encerrar).")
    while True:
        try:
            pergunta = input("\nVocê: ").strip()
        except EOFError:
            break
        if pergunta.lower() in ("sair", "tchau"):
            break
        if not pergunta:
            continue
        t0 = time.time()
        try:
            resposta = c.responder(pergunta)
        except OSError as e:
            print(f"Não consegui falar com o Ollama ({e}). Ele está rodando?")
            continue
        print(f"Sexta-feira: {resposta}  ({time.time() - t0:.1f}s, {c.ultimo_provedor})")
