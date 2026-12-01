# Diario di sviluppo – PW 26

## Fase 0 – Preparazione dell'ambiente di sviluppo

**Periodo:** [data inizio] – [data fine]
**Ore dedicate:** [4h]

### Obiettivo
Predisporre l'ambiente di sviluppo e il repository Git per il progetto.

### Hardware e software
- **PC:** Acer Predator PHN16S-71, Intel Core Ultra 9 275HX, 32 GB di RAM, NVIDIA GeForce RTX 5070 Laptop con 8 GB di memoria dedicata, Windows 11 Pro.
- **Strumenti installati:** Visual Studio Code (estensioni: Python, Ruff, GitLens, SQLite Viewer, Markdown All in One), Python 3.15.2, Git, Node.js 26.13.1 (LTS, necessario solo per MCP Inspector), Ollama [versione]??.
- **Repository:** https://github.com/Tud998/pw26-Tudor-Gabriel-Blaga (pubblico, licenza MIT).

### Attività svolte
1. Installazione degli strumenti e verifica da terminale delle versioni.
2. Creazione del repository su GitHub e clonazione in locale.
3. Creazione dell'ambiente virtuale Python (`.venv`).
4. Creazione della struttura del progetto: `backend/`, `mcp_server/`, `harness/`, `tests/`, `logs/`, `docs/`.
5. Primo commit e push sul repository.

### Difficoltà incontrate e soluzioni
- **Scelta della versione di Python.** La traccia di riferimento indicava 3.11 come minimo, ma erano disponibili versioni più recenti. Ho installato la 3.15.2. Possibile rischio: alcune librerie potrebbero non essere ancora compatibili; in tal caso installerò la 3.14 e ricreerò l'ambiente virtuale.
- **Ollama non riconosciuto dal terminale.** Il terminale era stato aperto prima dell'installazione e non vedeva ancora il programma. [Descrivere come è stato risolto.]
- **`npm` e `npx` bloccati da PowerShell.** La policy di sistema impediva l'esecuzione di script. Ho impostato la policy `RemoteSigned` limitata al mio utente.
- **Errore 400 nel `git clone`.** Nell'indirizzo erano rimaste le parentesi `< >` del segnaposto. Le ho rimosse.
- **`.gitignore` segnalato come sola lettura.** Il file era aperto in una vista non modificabile; ho aggiunto la riga necessaria da terminale.
- **Impossibile attivare l'ambiente virtuale.** Prima un errore di sintassi (serve `.\` davanti al percorso), poi ho scoperto che `Activate.ps1` era stato creato come cartella e non come file. Ho cancellato e ricreato l'ambiente.
- **Push rifiutato da GitHub (errore GH007).** GitHub blocca i commit che contengono l'email reale quando la privacy è attiva. Ho configurato Git con l'indirizzo `noreply` di GitHub e corretto il commit con `git commit --amend --reset-author`.
- **"Nothing to commit" sul diario.** Avevo lanciato `git add` e `commit` senza aver modificato il file; Git registra solo i file effettivamente cambiati e salvati.

### Uso di assistenti AI
Per questa fase mi sono fatto guidare da un assistente AI (Claude) nelle istruzioni di installazione e nella diagnosi degli errori. [Indicare eventuali altri strumenti.]

### Prossimi passi
- Verificare Ollama con un primo modello da 7-8B, controllando l'uso della GPU e misurando la latenza.
- Fissare il dominio aziendale e redigere la bozza di processo As-Is/To-Be.