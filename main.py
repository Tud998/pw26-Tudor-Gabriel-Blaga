import asyncio
import subprocess
import time
import urllib.request
from pathlib import Path

import yaml
from rich.console import Console
from rich.markdown import Markdown
from rich.panel import Panel
from rich.prompt import Prompt

from harness.agent import AgentHarness
from harness.audit_logger import AuditLogger
from harness.llm_provider import crea_provider_da_config

console = Console()


def carica_configurazione(percorso: str = "config.yaml") -> dict:
    """Legge il file config.yaml e lo restituisce come dizionario Python."""
    file_cfg = Path(percorso)
    if not file_cfg.exists():
        raise FileNotFoundError(f"File di configurazione '{percorso}' non trovato.")
    with open(file_cfg, "r", encoding="utf-8") as f:
        return yaml.safe_load(f) or {}


def assicura_ollama_attivo(base_url: str) -> None:
    """Verifica se Ollama risponde; in caso contrario lo avvia in background."""
    url_check = f"{base_url.rstrip('/')}/api/tags"
    try:
        urllib.request.urlopen(url_check, timeout=2)
        return
    except Exception:
        pass

    subprocess.Popen(
        ["ollama", "serve"],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    for _ in range(15):
        time.sleep(0.5)
        try:
            urllib.request.urlopen(url_check, timeout=1)
            return
        except Exception:
            continue


async def avvia_chat() -> None:
    config = carica_configurazione()
    logger = AuditLogger()
    provider = crea_provider_da_config(config)
    max_iter = int(config.get("agent", {}).get("max_iterations", 6))

    agente = AgentHarness(
        llm_provider=provider,
        audit_logger=logger,
        max_iterations=max_iter,
    )

    with console.status("[cyan]Inizializzazione Ollama, caricamento modello in VRAM e avvio server MCP...[/cyan]"):
        llm_cfg = config.get("llm", {})
        if str(llm_cfg.get("provider", "ollama")).lower() == "ollama":
            assicura_ollama_attivo(llm_cfg.get("base_url", "http://localhost:11434"))
        provider.warm_up()

    async with agente:
        console.print(
            Panel(
                "[bold cyan]Assistente Back-Office — Autoricambi LTItaly S.p.A.[/bold cyan]\n"
                f"Modello attivo: [green]{provider.model}[/green] (caldo in memoria) | Log: [dim]{logger.file_path}[/dim]\n"
                "Scrivi la tua richiesta oppure [bold]esci[/bold] per terminare.",
                border_style="cyan",
            )
        )

        while True:
            try:
                richiesta = Prompt.ask("\n[bold green]Operatore[/bold green]").strip()
            except (KeyboardInterrupt, EOFError):
                break

            if not richiesta:
                continue
            if richiesta.lower() in ("esci", "exit", "quit"):
                break

            t_inizio = time.perf_counter()
            console.print("[dim cyan]Elaborazione...[/dim cyan]")
            risposta = await agente.esegui_richiesta(richiesta)
            durata = time.perf_counter() - t_inizio

            console.print(
                Panel(
                    Markdown(risposta),
                    title=f"Agente AI ({durata:.1f}s)",
                    border_style="blue",
                )
            )

    totale_token = logger.totale_token_prompt + logger.totale_token_completamento
    console.print(
        f"\n[dim]Sessione terminata. Token totali consumati: {totale_token} | "
        f"Log salvato in: {logger.file_path}[/dim]"
    )


if __name__ == "__main__":
    asyncio.run(avvia_chat())