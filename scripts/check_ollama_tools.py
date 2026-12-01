# 1. Importiamo la libreria ufficiale per interagire con il server locale di Ollama
import ollama

# 2. Definiamo il "catalogo" degli strumenti (tools) che il modello può decidere di usare.
# È una lista di dizionari che segue lo standard JSON Schema.
# NOTA: Qui stiamo solo DESCRIVENDO la funzione al modello, non la stiamo ancora eseguendo.
tools = [
    {
        "type": "function",  # Indica al modello che questo strumento è una funzione chiamabile
        "function": {
            # Il nome univoco della funzione che il modello dovrà richiedere
            "name": "verifica_giacenza",
            
            # La descrizione è fondamentale: il modello la legge per capire QUANDO usare questo tool
            "description": "Restituisce la giacenza a magazzino di un prodotto dato il suo codice SKU.",
            
            # Definizione degli argomenti (input) che la funzione si aspetta di ricevere
            "parameters": {
                "type": "object",  # Gli argomenti vengono sempre passati come un oggetto chiave-valore (dizionario)
                "properties": {
                    # Definiamo il singolo parametro 'sku'
                    "sku": {
                        "type": "string",  # Il tipo di dato atteso (stringa di testo)
                        # Aiuta il modello a capire il formato esatto da estrarre dalla frase dell'utente
                        "description": "Codice SKU nel formato PRD-1234",
                    }
                },
                # Lista dei parametri obbligatori: il modello NON può chiamare la funzione senza aver trovato lo 'sku'
                "required": ["sku"],
            },
        },
    }
]

# 3. Eseguiamo la chiamata al modello LLM locale
r = ollama.chat(
    # Specifichiamo il modello da usare (Qwen 3 da 8 miliardi di parametri, che supporta nativamente i tools)
    model="qwen3:8b",
    
    # La cronologia della chat. Qui c'è solo il messaggio dell'utente con il codice 'PRD-0102' da estrarre
    messages=[
        {"role": "user", "content": "Quanti pezzi abbiamo del prodotto PRD-0102?"}
    ],
    
    # Passiamo al modello la lista degli strumenti definita sopra, rendendolo consapevole delle sue "capacità"
    tools=tools,
    
    # Impostiamo la temperature a 0 per eliminare la creatività/casualità:
    # nel tool calling serve precisione deterministica per estrarre i dati senza inventare nulla
    options={"temperature": 0},
)

# 4. Stampiamo la decisione del modello.
# Invece di rispondere a parole (r.message.content, che sarà vuoto), il modello compila 'tool_calls'.
# L'output sarà una struttura dati che dice al nostro programma Python:
# "Ehi, per rispondere devi eseguire 'verifica_giacenza' passando {'sku': 'PRD-0102'}"
print(r.message.tool_calls)
