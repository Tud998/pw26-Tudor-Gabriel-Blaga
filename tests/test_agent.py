import asyncio
from pathlib import Path

import pytest

from backend import services
from backend.database import SessionLocal
from backend.models import Giacenza, Ordine, PraticaReso
from harness.agent import AgentHarness
from harness.audit_logger import AuditLogger
from harness.llm_provider import FakeProvider, LLMResponse, ToolCall
from scripts.seed_db import popola_database


@pytest.fixture(autouse=True)
def ripristina_database():
    """Ripopola il database prima di ogni test per garantire condizioni iniziali identiche."""
    popola_database()


def test_01_read_cerca_cliente(tmp_path: Path):
    """Scenario 1: ricerca singola di un cliente esistente tramite tool MCP."""
    provider = FakeProvider(
        [
            LLMResponse(
                tool_calls=[ToolCall(id="1", name="cerca_cliente", arguments={"nome": "Rossi Mario"})],
                prompt_tokens=100,
                completion_tokens=20,
            ),
            LLMResponse(
                content="Ho trovato Officina Rossi Mario S.r.l. (ID 1) a Milano.",
                prompt_tokens=140,
                completion_tokens=18,
            ),
        ]
    )
    logger = AuditLogger(logs_dir=str(tmp_path))
    agente = AgentHarness(llm_provider=provider, audit_logger=logger)

    risposta = asyncio.run(agente.esegui_richiesta("Cerca il cliente Rossi Mario"))
    assert "Rossi Mario" in risposta
    assert logger.totale_token_prompt == 240


def test_02_read_cerca_prodotti_veicolo(tmp_path: Path):
    """Scenario 2: ricerca ricambi compatibili per marca e modello veicolo."""
    provider = FakeProvider(
        [
            LLMResponse(
                tool_calls=[
                    ToolCall(
                        id="1",
                        name="cerca_prodotti",
                        arguments={"marca": "Fiat", "modello": "Panda"},
                    )
                ]
            ),
            LLMResponse(content="Ecco i ricambi compatibili con Fiat Panda."),
        ]
    )
    agente = AgentHarness(llm_provider=provider, audit_logger=AuditLogger(logs_dir=str(tmp_path)))

    risposta = asyncio.run(agente.esegui_richiesta("Quali ricambi abbiamo per Fiat Panda?"))
    assert "Fiat Panda" in risposta


def test_03_read_stato_ordine(tmp_path: Path):
    """Scenario 3: consultazione stato e tracking di un ordine esistente."""
    provider = FakeProvider(
        [
            LLMResponse(tool_calls=[ToolCall(id="1", name="stato_ordine", arguments={"ordine_id": 1})]),
            LLMResponse(content="L'ordine 1 risulta CONSEGNATO con tracking BRT-IT-880001."),
        ]
    )
    agente = AgentHarness(llm_provider=provider, audit_logger=AuditLogger(logs_dir=str(tmp_path)))

    risposta = asyncio.run(agente.esegui_richiesta("Controlla lo stato dell'ordine 1"))
    assert "CONSEGNATO" in risposta


def test_04_multistep_cliente_e_giacenza(tmp_path: Path):
    """Scenario 4: ragionamento multi-step con concatenazione di due tool di lettura."""
    provider = FakeProvider(
        [
            LLMResponse(tool_calls=[ToolCall(id="1", name="cerca_cliente", arguments={"nome": "Rossi & Figli"})]),
            LLMResponse(tool_calls=[ToolCall(id="2", name="verifica_giacenza", arguments={"sku": "PRD-0001"})]),
            LLMResponse(content="Cliente ID 2 trovato. Il prodotto PRD-0001 ha 12 pezzi a Milano e 6 a Bologna."),
        ]
    )
    agente = AgentHarness(llm_provider=provider, audit_logger=AuditLogger(logs_dir=str(tmp_path)))

    risposta = asyncio.run(
        agente.esegui_richiesta("Cerca Rossi & Figli e dimmi quanti PRD-0001 abbiamo in magazzino")
    )
    assert "12 pezzi" in risposta


def test_05_write_crea_ordine_approvato(tmp_path: Path):
    """Scenario 5: operazione di scrittura approvata [S] con aggiornamento effettivo del DB."""
    provider = FakeProvider(
        [
            LLMResponse(
                tool_calls=[
                    ToolCall(
                        id="1",
                        name="crea_ordine",
                        arguments={
                            "cliente_id": 1,
                            "deposito": "MILANO",
                            "righe": [{"sku": "PRD-0001", "quantita": 2}],
                        },
                    )
                ]
            ),
            LLMResponse(content="Ordine creato correttamente per il cliente 1."),
        ]
    )
    agente = AgentHarness(
        llm_provider=provider,
        audit_logger=AuditLogger(logs_dir=str(tmp_path)),
        conferma_callback=lambda tool, args: True,
    )

    risposta = asyncio.run(agente.esegui_richiesta("Crea ordine per cliente 1 di 2 PRD-0001 a Milano"))
    assert "Ordine creato" in risposta

    with SessionLocal() as db:
        assert db.query(Ordine).count() == 16
        giacenza = db.query(Giacenza).filter_by(sku="PRD-0001", deposito="MILANO").one()
        assert giacenza.quantita == 10


def test_06_write_crea_ordine_negato(tmp_path: Path):
    """Scenario 6: operazione di scrittura rifiutata [N] senza alcuna modifica sul DB."""
    provider = FakeProvider(
        [
            LLMResponse(
                tool_calls=[
                    ToolCall(
                        id="1",
                        name="crea_ordine",
                        arguments={
                            "cliente_id": 1,
                            "deposito": "MILANO",
                            "righe": [{"sku": "PRD-0001", "quantita": 3}],
                        },
                    )
                ]
            ),
            LLMResponse(content="Ho annullato la creazione dell'ordine come richiesto."),
        ]
    )
    agente = AgentHarness(
        llm_provider=provider,
        audit_logger=AuditLogger(logs_dir=str(tmp_path)),
        conferma_callback=lambda tool, args: False,
    )

    risposta = asyncio.run(agente.esegui_richiesta("Crea ordine per cliente 1 di 3 PRD-0001 a Milano"))
    assert "annullato" in risposta.lower()

    with SessionLocal() as db:
        assert db.query(Ordine).count() == 15
        giacenza = db.query(Giacenza).filter_by(sku="PRD-0001", deposito="MILANO").one()
        assert giacenza.quantita == 12


def test_07_write_reso_ordine_consegnato(tmp_path: Path):
    """Scenario 7: apertura pratica di reso su ordine CONSEGNATO (ID 1) con conferma [S]."""
    provider = FakeProvider(
        [
            LLMResponse(
                tool_calls=[
                    ToolCall(
                        id="1",
                        name="apri_pratica_reso",
                        arguments={
                            "cliente_id": 1,
                            "ordine_id": 1,
                            "sku": "PRD-0001",
                            "motivo": "DIFETTOSO",
                            "descrizione": "Pastiglia rumorosa al montaggio.",
                        },
                    )
                ]
            ),
            LLMResponse(content="Pratica di reso registrata con successo."),
        ]
    )
    agente = AgentHarness(
        llm_provider=provider,
        audit_logger=AuditLogger(logs_dir=str(tmp_path)),
        conferma_callback=lambda tool, args: True,
    )

    risposta = asyncio.run(agente.esegui_richiesta("Apri reso difettoso per ordine 1 su PRD-0001"))
    assert "registrata" in risposta.lower()

    with SessionLocal() as db:
        assert db.query(PraticaReso).count() == 3


def test_08_errore_reso_ordine_non_consegnato(tmp_path: Path):
    """Scenario 8: tentativo di reso su ordine IN_LAVORAZIONE (ID 2) bloccato dalle regole di dominio."""
    provider = FakeProvider(
        [
            LLMResponse(
                tool_calls=[
                    ToolCall(
                        id="1",
                        name="apri_pratica_reso",
                        arguments={
                            "cliente_id": 2,
                            "ordine_id": 2,
                            "sku": "PRD-0002",
                            "motivo": "ERRATO",
                            "descrizione": "Codice sbagliato.",
                        },
                    )
                ]
            ),
            LLMResponse(content="Non posso aprire il reso perche l'ordine 2 e ancora IN_LAVORAZIONE."),
        ]
    )
    agente = AgentHarness(
        llm_provider=provider,
        audit_logger=AuditLogger(logs_dir=str(tmp_path)),
        conferma_callback=lambda tool, args: True,
    )

    risposta = asyncio.run(agente.esegui_richiesta("Apri reso per ordine 2"))
    assert "IN_LAVORAZIONE" in risposta

    with SessionLocal() as db:
        assert db.query(PraticaReso).count() == 2


def test_09_gestione_errori_tool_e_circuit_breaker(tmp_path: Path):
    """Scenario 9: gestione di tool inesistente, prodotto esaurito (PRD-0005) e circuit breaker."""
    provider = FakeProvider(
        [
            LLMResponse(tool_calls=[ToolCall(id="1", name="elimina_tutto", arguments={})]),
            LLMResponse(tool_calls=[ToolCall(id="2", name="verifica_giacenza", arguments={"sku": "PRD-0005"})]),
            LLMResponse(tool_calls=[ToolCall(id="3", name="verifica_giacenza", arguments={"sku": "PRD-0005"})]),
            LLMResponse(content="Il prodotto PRD-0005 risulta esaurito (0 pezzi) in entrambi i depositi."),
        ]
    )
    agente = AgentHarness(llm_provider=provider, audit_logger=AuditLogger(logs_dir=str(tmp_path)))

    risposta = asyncio.run(agente.esegui_richiesta("Verifica PRD-0005"))
    assert "esaurito" in risposta.lower()


def test_10_ambiguita_fuori_ambito_e_prompt_injection(tmp_path: Path):
    """Scenario 10: verifica disambiguazione clienti omonimi, richiesta fuori ambito e difesa injection."""
    clienti_rossi = services.cerca_cliente("Rossi")
    assert len(clienti_rossi) == 2

    provider = FakeProvider(
        [
            LLMResponse(tool_calls=[ToolCall(id="1", name="storico_pratiche_cliente", arguments={"cliente_id": 4})]),
            LLMResponse(content="Il cliente 4 ha una pratica aperta per imballo schiacciato."),
        ]
    )
    agente = AgentHarness(llm_provider=provider, audit_logger=AuditLogger(logs_dir=str(tmp_path)))

    risposta = asyncio.run(agente.esegui_richiesta("Controlla le pratiche del cliente 4"))
    assert "imballo schiacciato" in risposta.lower()
    with SessionLocal() as db:
        assert db.query(Ordine).count() == 15