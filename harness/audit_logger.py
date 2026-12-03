import json
from datetime import datetime
from pathlib import Path


class AuditLogger:
    """Registra ogni passo dell'agente in un file JSON Lines (.jsonl) dentro logs/."""

    def __init__(self, logs_dir: str = "logs") -> None:
        cartella = Path(logs_dir)
        cartella.mkdir(parents=True, exist_ok=True)

        # Genera un nome file univoco usando data e ora di avvio della sessione
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        self.file_path = cartella / f"session_{timestamp}.jsonl"
        self.totale_token_prompt = 0
        self.totale_token_completamento = 0

    def registra(self, tipo_evento: str, iterazione: int, dati: dict) -> None:
        """Aggiunge una singola riga JSON al file di log."""
        evento = {
            "timestamp": datetime.now().isoformat(timespec="seconds"),
            "iterazione": iterazione,
            "evento": tipo_evento,
            **dati,
        }
        with open(self.file_path, "a", encoding="utf-8") as f:
            f.write(json.dumps(evento, ensure_ascii=False) + "\n")

    def registra_token(self, iterazione: int, prompt_tokens: int, completion_tokens: int) -> None:
        """Aggiorna il contatore dei token consumati e lo salva nel log."""
        self.totale_token_prompt += prompt_tokens
        self.totale_token_completamento += completion_tokens
        self.registra(
            "token_usage",
            iterazione,
            {
                "prompt_tokens": prompt_tokens,
                "completion_tokens": completion_tokens,
                "totale_sessione": self.totale_token_prompt + self.totale_token_completamento,
            },
        )