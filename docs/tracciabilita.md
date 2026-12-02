# Matrice di Tracciabilità (Obiettivi PW 26 - Casi d'Uso - Tool - KPI)

| ID | Requisito / Obiettivo Traccia PW 26 | Casi d'Uso | Tool MCP Coinvolti | Componente Tecnico / Vincolo | KPI / Metrica di Verifica |
|---|---|---|---|---|---|
| R1 | Ricerca anagrafica clienti e catalogo ricambi per codice o veicolo | UC1, UC2 | `cerca_cliente`, `cerca_prodotti` (Read) | Service Layer + SQLite 3NF | KPI 1 (Tempo <= 3 min), KPI 2 (1 sistema) |
| R2 | Controllo disponibilità multi-deposito (Milano/Bologna) | UC3 | `verifica_giacenza` (Read) | Query aggregata su giacenze | KPI 1 (Tempo <= 3 min), KPI 3 (Errori <= 1%) |
| R3 | Monitoraggio stato ordini, spedizioni e storico resi/garanzie | UC4, UC5 | `stato_ordine`, `storico_pratiche_cliente` (Read) | Server MCP FastMCP (`stdio`) | KPI 2 (1 sistema), KPI 4 (Successo >= 80%) |
| R4 | Creazione nuovo ordine con riserva giacenza atomica | UC6 | `crea_ordine` (Write) | Transazione ACID + `richiesta_id` | KPI 3 (Errori <= 1%), Integrità DB |
| R5 | Apertura pratica di reso/garanzia su ordini consegnati | UC7 | `apri_pratica_reso` (Write) | Validazione precondizioni dominio | KPI 4 (Successo >= 80%), Integrità DB |
| R6 | Controllo Human-in-the-Loop prima di ogni scrittura | UC6, UC7 | `crea_ordine`, `apri_pratica_reso` | Interceptor Harness (`readOnlyHint=False`, fail-closed) | 100% scritture bloccate senza conferma [S/N] |
| R7 | Gestione richieste ambigue, fuori ambito, errori tool e loop | UC8 | Nessuno / Gestione errori strutturati | FSM Harness (`MAX_ITERATIONS`, `jsonschema`, Circuit Breaker) | KPI 4 (Successo >= 80%), Zero loop infiniti |
| R8 | Indipendenza dal modello LLM e inferenza locale | UC1..UC8 | Tutti | Interfaccia `LLMProvider` (Ollama / OpenAI-compat) | KPI 5 (Latenza), KPI 6 (Costo token/energia) |
| R9 | Osservabilità e audit completo di ogni passo | UC1..UC8 | Tutti | `AuditLogger` (Observer) -> JSON Lines (`.jsonl`) | KPI 5 (Latenza), KPI 6 (Token consumati) |
