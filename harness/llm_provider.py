import json
import os
import urllib.request
from abc import ABC, abstractmethod
from dataclasses import dataclass, field

from ollama import Client


@dataclass
class ToolCall:
    """Rappresenta una richiesta di chiamata a un tool generata dal modello."""

    id: str
    name: str
    arguments: dict


@dataclass
class LLMResponse:
    """Risposta normalizzata restituita da qualsiasi modello LLM."""

    content: str = ""
    tool_calls: list[ToolCall] = field(default_factory=list)
    prompt_tokens: int = 0
    completion_tokens: int = 0


class LLMProvider(ABC):
    """Interfaccia astratta: permette di cambiare modello senza modificare l'agente."""

    def warm_up(self) -> None:
        """Pre-carica il modello in memoria all'avvio (opzionale per provider cloud)."""
        pass

    @abstractmethod
    def chat(self, messages: list[dict], tools: list[dict]) -> LLMResponse:
        """Invia messaggi e tool al modello e restituisce una risposta uniforme."""
        pass


class OllamaProvider(LLMProvider):
    """Implementazione concreta per modelli locali eseguiti tramite Ollama."""

    def __init__(
        self,
        model: str = "qwen3:8b",
        base_url: str = "http://localhost:11434",
        temperature: float = 0.0,
        num_ctx: int = 4096,
        keep_alive: str = "15m",
    ) -> None:
        self.model = model
        self.base_url = base_url
        self.temperature = temperature
        self.num_ctx = num_ctx
        self.keep_alive = keep_alive
        self.client = Client(host=base_url)

    def warm_up(self) -> None:
        """Forza il caricamento immediato del modello in VRAM prima della prima domanda."""
        self.client.chat(
            model=self.model,
            messages=[{"role": "user", "content": "/no_think ok"}],
            options={"num_ctx": self.num_ctx, "num_predict": 1},
            keep_alive=self.keep_alive,
        )

    def chat(self, messages: list[dict], tools: list[dict]) -> LLMResponse:
        risposta = self.client.chat(
            model=self.model,
            messages=messages,
            tools=tools if tools else None,
            options={
                "temperature": self.temperature,
                "num_ctx": self.num_ctx,
            },
            keep_alive=self.keep_alive,
        )

        messaggio = risposta.message
        testo = messaggio.content or ""
        chiamate_tool: list[ToolCall] = []

        if messaggio.tool_calls:
            for idx, tc in enumerate(messaggio.tool_calls, start=1):
                argomenti = tc.function.arguments
                if isinstance(argomenti, str):
                    argomenti = json.loads(argomenti)
                chiamate_tool.append(
                    ToolCall(
                        id=f"call_{idx}",
                        name=tc.function.name,
                        arguments=dict(argomenti),
                    )
                )

        return LLMResponse(
            content=testo,
            tool_calls=chiamate_tool,
            prompt_tokens=risposta.prompt_eval_count or 0,
            completion_tokens=risposta.eval_count or 0,
        )

class OpenAICompatibleProvider(LLMProvider):
    """Implementazione alternativa per API cloud o server compatibili OpenAI (es. Groq, LM Studio)."""

    def __init__(
        self,
        model: str,
        base_url: str = "https://api.openai.com/v1",
        api_key_env: str = "OPENAI_API_KEY",
        temperature: float = 0.0,
    ) -> None:
        self.model = model
        self.base_url = base_url.rstrip("/")
        self.api_key = os.getenv(api_key_env, "")
        self.temperature = temperature

    def chat(self, messages: list[dict], tools: list[dict]) -> LLMResponse:
        payload: dict = {
            "model": self.model,
            "messages": messages,
            "temperature": self.temperature,
        }
        if tools:
            payload["tools"] = tools

        req = urllib.request.Request(
            url=f"{self.base_url}/chat/completions",
            data=json.dumps(payload).encode("utf-8"),
            headers={
                "Content-Type": "application/json",
                "Authorization": f"Bearer {self.api_key}",
            },
            method="POST",
        )

        with urllib.request.urlopen(req, timeout=60) as resp:
            dati = json.loads(resp.read().decode("utf-8"))

        scelta = dati["choices"][0]["message"]
        testo = scelta.get("content") or ""
        chiamate_tool: list[ToolCall] = []

        for tc in scelta.get("tool_calls") or []:
            fn = tc["function"]
            argomenti = fn.get("arguments", "{}")
            if isinstance(argomenti, str):
                argomenti = json.loads(argomenti)
            chiamate_tool.append(
                ToolCall(
                    id=tc.get("id", "call_1"),
                    name=fn["name"],
                    arguments=argomenti,
                )
            )

        usage = dati.get("usage") or {}
        return LLMResponse(
            content=testo,
            tool_calls=chiamate_tool,
            prompt_tokens=usage.get("prompt_tokens", 0),
            completion_tokens=usage.get("completion_tokens", 0),
        )


class FakeProvider(LLMProvider):
    """Provider fittizio per eseguire test automatici senza avviare Ollama."""

    def __init__(self, risposte_programmate: list[LLMResponse]) -> None:
        self.risposte = list(risposte_programmate)

    def chat(self, messages: list[dict], tools: list[dict]) -> LLMResponse:
        if not self.risposte:
            return LLMResponse(content="Nessuna altra risposta programmata.")
        return self.risposte.pop(0)


def crea_provider_da_config(config: dict) -> LLMProvider:
    """Legge la sezione 'llm' di config.yaml e istanzia il provider scelto."""
    llm_cfg = config.get("llm", {})
    tipo = str(llm_cfg.get("provider", "ollama")).strip().lower()

    if tipo == "ollama":
        return OllamaProvider(
            model=llm_cfg.get("model", "qwen3:8b"),
            base_url=llm_cfg.get("base_url", "http://localhost:11434"),
            temperature=float(llm_cfg.get("temperature", 0.0)),
            num_ctx=int(llm_cfg.get("num_ctx", 8192)),
        )
    if tipo == "openai_compatible":
        return OpenAICompatibleProvider(
            model=llm_cfg.get("model", "gpt-4o-mini"),
            base_url=llm_cfg.get("base_url", "https://api.openai.com/v1"),
            api_key_env=llm_cfg.get("api_key_env", "OPENAI_API_KEY"),
            temperature=float(llm_cfg.get("temperature", 0.0)),
        )

    raise ValueError(f"Provider LLM '{tipo}' non supportato in config.yaml.")