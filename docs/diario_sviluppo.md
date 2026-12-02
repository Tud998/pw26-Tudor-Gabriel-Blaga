Diario di sviluppo – PW 26

Integrazione di AI agent nel sistema informativo di un'impresa: server MCP e harness agentico (L-31, Informatica per le Aziende Digitali)

Repository: https://github.com/Tud998/pw26-Tudor-Gabriel-Blaga

Fase 0 – Preparazione dell'ambiente di sviluppo

Periodo: 26/11/2026 – 01/12/2026 [verificare le date]
Ore dedicate: [8]
Stato: conclusa

Obiettivo

Predisporre l'ambiente di sviluppo, il repository Git e un modello linguistico locale funzionante, verificando che sia in grado di invocare tool.

Hardware e software
PC: Acer Predator PHN16S-71, Intel Core Ultra 9 275HX, 32 GB di RAM, NVIDIA GeForce RTX 5070 Laptop con 8 GB di memoria dedicata, Windows 11 Pro.
Strumenti: Visual Studio Code (estensioni: Python, Ruff, GitLens, SQLite Viewer, Markdown All in One), Python 3.15.2, Git [versione], Node.js 26.13.1 LTS (necessario solo per MCP Inspector), Ollama 0.40.19.
Modello locale: Qwen3 8B (qwen3:8b, circa 5,2 GB), scelto perché supporta il tool calling e rientra negli 8 GB di memoria della GPU.
Repository: pubblico, licenza MIT, con struttura backend/, mcp_server/, harness/, tests/, logs/, docs/, scripts/.
Attività svolte
Installazione degli strumenti e verifica delle versioni da terminale.
Creazione del repository su GitHub e clonazione in locale.
Creazione dell'ambiente virtuale Python (.venv).
Creazione della struttura del progetto, primo commit e push.
Download del modello Qwen3 8B e prove di velocità e di utilizzo della GPU.
Test del tool calling con lo script scripts/check_ollama_tools.py.
Aggiornamento dei driver NVIDIA e nuovo controllo dell'uso della GPU.
Misure sul modello locale
Prova	Analisi del prompt	Generazione	Note
A freddo, ragionamento attivo	0,9 token/s (17 token in 18,6 s)	34,5 token/s	1.052 token generati, 49 s totali
Ragionamento disattivato	36 token/s	48 token/s	480 token generati
A caldo, ragionamento attivo	143 token/s	48–53 token/s	cache del prompt attiva
ollama ps: 100% GPU, 5,6 GB occupati, contesto di 4096 token (valore di default), confermato anche dopo l'aggiornamento dei driver.
La prima richiesta dopo il caricamento del modello costa circa 20 secondi: è un dato da considerare nella valutazione dei tempi di risposta.
Il ragionamento attivo di default genera molti token aggiuntivi (circa 400 per una domanda semplice): influisce su latenza e costo in token, e verrà trattato come variabile da misurare.
Test del tool calling

Con un solo tool (verifica_giacenza, parametro sku) e la richiesta «Quanti pezzi abbiamo del prodotto PRD-0102?», il modello ha restituito la chiamata corretta: verifica_giacenza con sku='PRD-0102'. Ripetizioni: [n/4 corrette]. È un caso semplice (un tool, un parametro): l'affidabilità con più tool e richieste ambigue sarà verificata nell'harness.

Osservazioni sul comportamento del modello

Nella prima prova il modello ha inventato dettagli non fondati (espressioni e significati inesistenti per la parola «cane»). È un esempio concreto di allucinazione, e motiva la scelta di far rispondere l'agente solo sulla base dei dati restituiti dai tool.

Difficoltà incontrate e soluzioni
Scelta della versione di Python. La traccia di riferimento indicava 3.11 come minimo. Ho verificato che la 3.15 è stabile da ottobre 2026 e che la 3.16 è ancora in sviluppo. Ho installato la 3.15.2; il rischio di librerie non ancora compatibili non si è presentato con ollama. Se emergerà con altre librerie, installerò la 3.14 e ricreerò l'ambiente.
ollama non riconosciuto dal terminale. Il terminale era stato aperto prima dell'installazione e non vedeva ancora il programma. [Descrivere come è stato risolto.]
npm e npx bloccati da PowerShell. La policy di sistema impediva l'esecuzione di script. Ho impostato la policy RemoteSigned limitata al mio utente.
Errore 400 nel git clone. Nell'indirizzo erano rimaste le parentesi < > del segnaposto. Le ho rimosse.
.gitignore segnalato come sola lettura. Il file era aperto in una vista non modificabile: ho aggiunto la riga necessaria da terminale.
Impossibile attivare l'ambiente virtuale. Prima un errore di sintassi (serve .\ davanti al percorso), poi ho scoperto che Activate.ps1 era stato creato come cartella invece che come file. Ho cancellato e ricreato l'ambiente.
Push rifiutato da GitHub (errore GH007). GitHub blocca i commit con l'email reale quando la privacy è attiva. Ho configurato Git con l'indirizzo noreply di GitHub e corretto il commit con git commit --amend --reset-author.
«Nothing to commit». Avevo lanciato git add e commit senza aver modificato (o salvato) il file: Git registra solo i file effettivamente cambiati.
Errori di battitura nei comandi (nome del modello, opzione --verbose, nome dello script): il messaggio «file does not exist» di Ollama indica un nome di modello sbagliato.
Script di test che non stampava nulla. Il file era rimasto vuoto perché il codice incollato non era stato salvato. Ho verificato la dimensione del file e salvato con Ctrl+S.
Analisi del prompt molto lenta alla prima richiesta. Era un avvio a freddo: a modello già caricato la velocità è risultata normale.
Strumenti di intelligenza artificiale utilizzati

Dichiaro l'uso di assistenti AI, come richiesto dalla traccia.

Claude (Anthropic), versione gratuita. Usato per l'analisi e il confronto delle scelte di setup (linguaggio, stack, versione di Python, modello linguistico, IDE, organizzazione del repository), per le istruzioni passo-passo di installazione e per la diagnosi degli errori incontrati. Ha inoltre prodotto la bozza di una guida operativa e una bozza di pianificazione per il template dell'elaborato.
Gemini (Google), versione Pro standard. Usato in parallelo per l'analisi del codice e per le modifiche su di esso. In questa fase: [specificare cosa è stato fatto, per esempio la revisione di scripts/check_ollama_tools.py].
Roadmap iniziale del progetto: [indicare con quale strumento è stata elaborata].

Modalità di lavoro: le indicazioni degli assistenti sono state eseguite e verificate da me nel mio ambiente; le scelte finali (linguaggio, stack, modello, dominio) sono mie. Dove possibile scrivo e modifico il codice personalmente, e indicherò di volta in volta in questo diario dove ho usato un assistente.

Tre prompt significativi della fase

I testi sono rielaborati per brevità e chiarezza: nella conversazione originale erano più estesi e informali.

1. Analisi iniziale del progetto

«Ho una traccia di project work (PW 26) con una roadmap di sviluppo. Come imposteresti il progetto e cosa miglioreresti? Preparami un documento con indicazioni per ogni parte e l'ordine di lavoro, e spiegami come impostare Git e quale IDE usare.»

Esito: documento con ordine di lavoro, sette miglioramenti proposti (tra cui eliminare il framework REST, costruire subito una prima versione end-to-end, test con un provider simulato, difesa dalla prompt injection) e indicazioni su Git e IDE. Mia decisione: adottare l'impostazione proposta, valutando io le singole modifiche.

2. Scelta del linguaggio

«Se realizzassi il progetto in C# invece che in Python, quali differenze ci sarebbero? Quale scelta è migliore secondo la tua analisi?»

Esito: confronto tra i due stack (librerie, validazione, rischio di usare framework agentici vietati) e consiglio di Python, motivato dalla maturità dell'ecosistema MCP e LLM e dal minor attrito di setup. Mia decisione: usare Python.

3. Verifica di una raccomandazione

«Perché hai indicato Python 3.11 e non le versioni più recenti, come la 3.15 o la 3.16?»

Esito: chiarito che 3.11 era la versione minima, non una raccomandazione; verificata la disponibilità della 3.15 e il fatto che la 3.16 è in sviluppo; consigliata la 3.14 per compatibilità. Mia decisione: installare la 3.15.2 e verificare io la compatibilità con le librerie.

Risultato della fase

Ambiente completo e funzionante, repository pubblico online, modello locale che usa interamente la GPU e chiama correttamente un tool di prova.

Prossimi passi – Fase 1: analisi del dominio
Scelta dell'impresa sintetica e scheda descrittiva.
Processo As-Is e To-Be con tempi dichiarati come ipotesi.
KPI, diagramma dei casi d'uso e matrice dei tool.