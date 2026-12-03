import sys
import uuid
from mcp.server.mcpserver import MCPServer
from mcp.types import ToolAnnotations
from pydantic import BaseModel, Field

from backend import services

# Inizializza il server MCP con un nome identificativo
mcp = MCPServer("autoricambi-ltitaly-mcp")


class RigaOrdineInput(BaseModel):
    sku: str = Field(description="Codice univoco del ricambio, es. PRD-0001")
    quantita: int = Field(gt=0, description="Quantita da ordinare (maggiore di 0)")


@mcp.tool(
    description="Cerca clienti (officine/carrozzerie) per ragione sociale. Richiede almeno 3 caratteri.",
    annotations=ToolAnnotations(read_only_hint=True),
)
def cerca_cliente(nome: str) -> dict:
    try:
        risultati = services.cerca_cliente(nome)
        return {"status": "ok", "risultati": risultati}
    except ValueError as e:
        return {"status": "error", "message": str(e)}
    except Exception as e:
        print(f"[ERRORE cerca_cliente] {e}", file=sys.stderr)
        return {"status": "error", "message": "Errore interno durante la ricerca cliente."}


@mcp.tool(
    description=(
        "Cerca ricambi a catalogo per codice SKU oppure per compatibilita veicolo "
        "(marca, modello, anno) o categoria (FRENI, FILTRI, MOTORE, SOSPENSIONI, ELETTRICA)."
    ),
    annotations=ToolAnnotations(read_only_hint=True),
)
def cerca_prodotti(
    codice: str | None = None,
    marca: str | None = None,
    modello: str | None = None,
    anno: int | None = None,
    categoria: str | None = None,
) -> dict:
    try:
        risultati = services.cerca_prodotti(
            codice=codice,
            marca=marca,
            modello=modello,
            anno=anno,
            categoria=categoria,
        )
        return {"status": "ok", "risultati": risultati}
    except ValueError as e:
        return {"status": "error", "message": str(e)}
    except Exception as e:
        print(f"[ERRORE cerca_prodotti] {e}", file=sys.stderr)
        return {"status": "error", "message": "Errore interno durante la ricerca prodotti."}


@mcp.tool(
    description="Verifica la giacenza disponibile a magazzino per uno SKU nei depositi MILANO e BOLOGNA.",
    annotations=ToolAnnotations(read_only_hint=True),
)
def verifica_giacenza(sku: str, deposito: str | None = None) -> dict:
    try:
        dati = services.verifica_giacenza(sku=sku, deposito=deposito)
        return {"status": "ok", "dati": dati}
    except ValueError as e:
        return {"status": "error", "message": str(e)}
    except Exception as e:
        print(f"[ERRORE verifica_giacenza] {e}", file=sys.stderr)
        return {"status": "error", "message": "Errore interno durante il controllo giacenza."}


@mcp.tool(
    description="Mostra stato (IN_LAVORAZIONE, SPEDITO, CONSEGNATO), tracking e articoli di un ordine.",
    annotations=ToolAnnotations(read_only_hint=True),
)
def stato_ordine(ordine_id: int) -> dict:
    try:
        dati = services.stato_ordine(ordine_id=ordine_id)
        return {"status": "ok", "dati": dati}
    except ValueError as e:
        return {"status": "error", "message": str(e)}
    except Exception as e:
        print(f"[ERRORE stato_ordine] {e}", file=sys.stderr)
        return {"status": "error", "message": "Errore interno durante la lettura ordine."}


@mcp.tool(
    description="Elenca lo storico delle pratiche di reso o garanzia aperte da un cliente.",
    annotations=ToolAnnotations(read_only_hint=True),
)
def storico_pratiche_cliente(cliente_id: int, stato: str | None = None) -> dict:
    try:
        pratiche = services.storico_pratiche_cliente(cliente_id=cliente_id, stato=stato)
        return {"status": "ok", "pratiche": pratiche}
    except ValueError as e:
        return {"status": "error", "message": str(e)}
    except Exception as e:
        print(f"[ERRORE storico_pratiche_cliente] {e}", file=sys.stderr)
        return {"status": "error", "message": "Errore interno durante la lettura pratiche."}


@mcp.tool(
    description=(
        "OPERAZIONE DI SCRITTURA: crea un nuovo ordine per un cliente e scala la giacenza "
        "dal deposito scelto (MILANO o BOLOGNA). Richiede conferma utente."
    ),
    annotations=ToolAnnotations(read_only_hint=False),
)
def crea_ordine(
    cliente_id: int,
    righe: list[RigaOrdineInput],
    deposito: str,
    richiesta_id: str | None = None,
) -> dict:
    try:
        id_univoco = richiesta_id or str(uuid.uuid4())
        righe_dict = [r.model_dump() for r in righe]
        risultato = services.crea_ordine(
            cliente_id=cliente_id,
            righe=righe_dict,
            deposito=deposito,
            richiesta_id=id_univoco,
        )
        return {"status": "ok", "ordine": risultato}
    except ValueError as e:
        return {"status": "error", "message": str(e)}
    except Exception as e:
        print(f"[ERRORE crea_ordine] {e}", file=sys.stderr)
        return {"status": "error", "message": "Errore interno durante la creazione ordine."}


@mcp.tool(
    description=(
        "OPERAZIONE DI SCRITTURA: apre una pratica di reso o garanzia per un articolo "
        "di un ordine gia CONSEGNATO. Motivi ammessi: DIFETTOSO, ERRATO, DANNEGGIATO."
    ),
    annotations=ToolAnnotations(read_only_hint=False),
)
def apri_pratica_reso(
    cliente_id: int,
    ordine_id: int,
    sku: str,
    motivo: str,
    descrizione: str,
    richiesta_id: str | None = None,
) -> dict:
    try:
        id_univoco = richiesta_id or str(uuid.uuid4())
        risultato = services.apri_pratica_reso(
            cliente_id=cliente_id,
            ordine_id=ordine_id,
            sku=sku,
            motivo=motivo,
            descrizione=descrizione,
            richiesta_id=id_univoco,
        )
        return {"status": "ok", "pratica": risultato}
    except ValueError as e:
        return {"status": "error", "message": str(e)}
    except Exception as e:
        print(f"[ERRORE apri_pratica_reso] {e}", file=sys.stderr)
        return {"status": "error", "message": "Errore interno durante l'apertura pratica reso."}


if __name__ == "__main__":
    # Avvia il server MCP sul canale standard input/output (stdio)
    mcp.run(transport="stdio")