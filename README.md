# pw26-Tudor-Gabriel-Blaga
# Assistente AI Back-Office — Autoricambi LTItaly S.p.A. (PW 26)

Prototipo di **AI Agent locale** integrato con il sistema informativo aziendale tramite **Model Context Protocol (MCP)**, sviluppato per il Project Work **PW 26** (*"Integrazione di AI agent nel sistema informativo di un'impresa: sviluppo di un server MCP e del relativo harness agentico"* — Corso di Laurea in Informatica per le Aziende Digitali L-31, Università Telematica Pegaso).

Il sistema assiste gli operatori del back-office di **Autoricambi LTItaly S.p.A.** (distributore B2B di ricambi automotive con depositi a **Milano** e **Bologna**) nella consultazione di anagrafiche clienti, compatibilità veicoli, giacenze di magazzino, tracciamento ordini e gestione operativa di nuovi ordini e pratiche di reso.

---

## Caratteristiche Principali e Conformità ai Vincoli di Progetto

- **Zero framework agentici ad alto livello:** il ciclo decisionale dell'agente (`harness/agent.py`) è implementato interamente da zero in Python senza l'impiego di LangChain, LangGraph, CrewAI o AutoGen, utilizzando esclusivamente l'SDK ufficiale `mcp` e la libreria client `ollama`.
- **Architettura a livelli (Layered Architecture):** separazione netta tra persistenza dati (`backend/`), server MCP (`mcp_server/`), orchestratore agentico (`harness/`) e interfaccia utente (`main.py`).
- **Sicurezza Human-in-the-Loop (*fail-closed*):** i tool esposti dal server MCP sono classificati tramite `ToolAnnotations(read_only_hint=...)`. Qualsiasi operazione di scrittura sul database (`crea_ordine`, `apri_pratica_reso`) viene intercettata dall'harness e richiede una conferma esplicita `[s/n]` all'operatore prima dell'esecuzione.
- **Disaccoppiamento del modello LLM:** il modulo `harness/llm_provider.py` implementa un layer di astrazione (`LLMProvider`) con adattatori intercambiabili (`OllamaProvider`, `OpenAICompatibleProvider`, `FakeProvider`), selezionabili modificando esclusivamente `config.yaml`.
- **Base dati relazionale normalizzata (3NF) e dati sintetici:** database SQLite in modalità WAL con 7 tabelle relazionali popolato tramite script deterministico (`scripts/seed_db.py`) con dati esclusivamente sintetici.
- **Osservabilità e Audit Trail:** ogni sessione registra cronologicamente prompt, iterazioni, chiamate ai tool, validazioni, esiti delle conferme `[s/n]` e token consumati in file strutturati JSON Lines (`logs/session_<timestamp>.jsonl`).

---

## Architettura del Sistema

```text
┌───────────────────────────┐
│   Operatore Back-Office   │
└─────────────┬─────────────┘
              │ Interazione CLI (Rich)
              ▼
┌───────────────────────────┐       ┌─────────────────────────────────┐
│      Harness Agentico     │◄─────►│  LLM Provider Abstraction Layer │
│    (harness/agent.py)     │       │   (Ollama qwen3:8b / OpenAI)    │
└─────────────┬─────────────┘       └─────────────────────────────────┘
              │ Protocollo MCP (JSON-RPC 2.0 su trasporto stdio)
              ▼
┌───────────────────────────┐
│        Server MCP         │
│  (mcp_server/server.py)   │  ──► 5 Tool Read-Only + 2 Tool Write
└─────────────┬─────────────┘
              │ Invocazione diretta funzioni di dominio
              ▼
┌───────────────────────────┐
│   Service Layer & ORM     │
│ (backend/services.py,     │  ──► Transazioni ACID, Idempotenza, 3NF
│  models.py, database.py)  │
└─────────────┬─────────────┘
              │
              ▼
┌───────────────────────────┐
│     Database SQLite       │
│  (data/autoricambi.db)    │
└───────────────────────────┘
```

---

## Catalogo dei Tool Esposti dal Server MCP

Il server `mcp_server/server.py` espone **7 tool** validati tramite Pydantic v2:

| Tool | Tipo (`read_only_hint`) | Conferma HITL | Descrizione |
| :--- | :---: | :---: | :--- |
| `cerca_cliente` | `True` (Read) | No | Cerca officine e carrozzerie per ragione sociale (minimo 3 caratteri). |
| `cerca_prodotti` | `True` (Read) | No | Ricerca ricambi a catalogo per codice SKU, categoria o compatibilità veicolo (marca, modello, anno). |
| `verifica_giacenza` | `True` (Read) | No | Verifica la disponibilità a magazzino di uno SKU nei depositi `MILANO` e `BOLOGNA`. |
| `stato_ordine` | `True` (Read) | No | Restituisce stato (`IN_LAVORAZIONE`, `SPEDITO`, `CONSEGNATO`), tracking e righe di un ordine. |
| `storico_pratiche_cliente` | `True` (Read) | No | Elenca le pratiche di reso/garanzia aperte o chiuse associate a un cliente. |
| `crea_ordine` | `False` (Write) | **Sì (`[s/n]`)** | Crea un nuovo ordine in transazione atomica e scala le giacenze dal deposito scelto. |
| `apri_pratica_reso` | `False` (Write) | **Sì (`[s/n]`)** | Apre una pratica di reso/garanzia per un articolo appartenente a un ordine già `CONSEGNATO`. |

---

## Requisiti di Sistema

- **Python:** versione 3.11 o superiore (sviluppato e testato su Python 3.15.2)
- **Ollama:** installato e attivo in locale ([ollama.com](https://ollama.com))
- **Modello LLM locale:** `qwen3:8b` (consigliati almeno 8 GB di VRAM o 16 GB di RAM unificata)

---

## Installazione e Configurazione

### 1. Clona il repository
```bash
git clone [https://github.com/Tudor-Gabriel-Blaga/pw26-Tudor-Gabriel-Blaga.git](https://github.com/Tudor-Gabriel-Blaga/pw26-Tudor-Gabriel-Blaga.git)
cd pw26-Tudor-Gabriel-Blaga
```

### 2. Crea e attiva l'ambiente virtuale Python
```bash
python -m venv .venv
```
- **Windows (PowerShell):**
  ```powershell
  .\.venv\Scripts\Activate.ps1
  ```
- **Linux / macOS:**
  ```bash
  source .venv/bin/activate
  ```

### 3. Installa le dipendenze
```bash
pip install -r requirements.txt
```

### 4. Scarica il modello locale con Ollama
```bash
ollama pull qwen3:8b
```

### 5. Inizializza il database SQLite con dati sintetici
```bash
python -m scripts.seed_db
```
Lo script genera `data/autoricambi.db` popolandolo in modo deterministico con **20 clienti**, **20 ricambi** (`PRD-0001` – `PRD-0020`), **15 ordini storici** e **2 pratiche di reso**.

---

## Avvio e Utilizzo dell'Agente CLI

Per avviare l'assistente interattivo da terminale (con ambiente `.venv` attivo):

```bash
python main.py
```

All'avvio, l'applicazione verifica automaticamente la disponibilità del servizio Ollama, pre-carica il modello in VRAM (`warm_up`) e avvia il server MCP persistente su canale `stdio`.

### Esempi di richieste supportate
- **Consultazione giacenze (Read):**  
  `Quanti pezzi abbiamo del prodotto PRD-0001 a Milano e Bologna?`
- **Ragionamento multi-step (Read + Read):**  
  `Cerca l'officina Rossi & Figli e controlla lo stato dell'ordine 2`
- **Creazione ordine con conferma Human-in-the-Loop (Write):**  
  `Crea un ordine per il cliente 1 di 2 pezzi di PRD-0001 dal deposito MILANO`
- **Apertura pratica di reso (Write con validazione stato ordine):**  
  `Apri una pratica di reso per il cliente 1 sull'ordine 1 per il ricambio PRD-0001 con motivo DIFETTOSO`
- **Chiusura sessione e riepilogo token:**  
  `esci`

---

## Configurazione e Sostituzione del Modello LLM

Il file `config.yaml` consente di modificare parametri operativi o sostituire il provider LLM senza intervenire sul codice dell'agente:

```yaml
llm:
  provider: "ollama"               # Valori supportati: "ollama" | "openai_compatible"
  model: "qwen3:8b"
  base_url: "http://localhost:11434"
  temperature: 0.0
  num_ctx: 4096
  keep_alive: "15m"

agent:
  max_iterations: 6
```

Per passare a un endpoint compatibile con le API OpenAI (es. Groq, LM Studio o OpenAI), è sufficiente impostare `provider: "openai_compatible"`, aggiornare `base_url` e `model` e definire la chiave API nella variabile d'ambiente `OPENAI_API_KEY`.

---

## Esecuzione della Suite di Test Automatici

Il progetto include una suite di **10 test end-to-end** (`tests/test_agent.py`) che verifica interrogazioni singole, ragionamento multi-step, operazioni di scrittura con conferma approvata (`[s]`) e negata (`[n]`), gestione degli errori di dominio, *circuit breaker* anti-loop, disambiguazione di clienti omonimi e resistenza a *prompt injection* nei dati del database:

```bash
pytest -v
```

Al termine dei test, è possibile ripristinare lo stato iniziale del database eseguendo nuovamente:

```bash
python -m scripts.seed_db
```

---

## Struttura del Repository

```text
pw26-Tudor-Gabriel-Blaga/
├── config.yaml                  # Parametri del provider LLM e limiti dell'agente
├── main.py                      # Entry point CLI con pre-caricamento modello e metriche
├── requirements.txt             # Dipendenze Python del progetto
├── backend/
│   ├── database.py              # Configurazione engine SQLite (WAL, foreign keys)
│   ├── models.py                # Modelli relazionali SQLAlchemy (7 tabelle in 3NF)
│   └── services.py              # Logica di dominio, controlli ACID e idempotenza
├── mcp_server/
│   └── server.py                # Server MCP stdio con 7 tool e annotazioni read/write
├── harness/
│   ├── agent.py                 # Ciclo agentico custom, JSON Schema guard e HITL
│   ├── audit_logger.py          # Logger strutturato JSON Lines (.jsonl) e token tracker
│   └── llm_provider.py          # Interfaccia astratta LLMProvider e adattatori concreti
├── scripts/
│   └── seed_db.py               # Popolamento deterministico del database con Faker
├── tests/
│   └── test_agent.py            # Suite pytest con 10 scenari funzionali e di sicurezza
└── docs/
    ├── diagrams/                # Diagrammi UML (casi d'uso, sequenza, classi) ed ER
    ├── diario_sviluppo.md       # Diario cronologico di sviluppo e dichiarazione AI
    └── tracciabilita.md         # Matrice di tracciabilità requisiti-tool-test
```