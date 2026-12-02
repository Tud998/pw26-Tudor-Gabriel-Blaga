from sqlalchemy import select

from backend.database import SessionLocal
from backend.models import (
    Cliente,
    CompatibilitaVeicolo,
    Giacenza,
    Ordine,
    PraticaReso,
    Prodotto,
    RigaOrdine,
)


def cerca_cliente(nome: str) -> list[dict]:
    """Cerca clienti per ragione sociale (minimo 3 caratteri)."""
    testo = nome.strip()
    if len(testo) < 3:
        raise ValueError("Inserisci almeno 3 caratteri per cercare un cliente.")

    with SessionLocal() as db:
        clienti = db.scalars(
            select(Cliente).where(Cliente.ragione_sociale.ilike(f"%{testo}%"))
        ).all()

        return [
            {
                "id": c.id,
                "ragione_sociale": c.ragione_sociale,
                "partita_iva": c.partita_iva,
                "citta": c.citta,
                "email": c.email,
                "telefono": c.telefono,
            }
            for c in clienti
        ]


def cerca_prodotti(
    codice: str | None = None,
    marca: str | None = None,
    modello: str | None = None,
    anno: int | None = None,
    categoria: str | None = None,
) -> list[dict]:
    """Cerca prodotti nel catalogo per codice SKU, categoria o veicolo compatibile."""
    if not any([codice, marca, modello, anno is not None, categoria]):
        raise ValueError(
            "Specifica almeno un criterio di ricerca (codice, marca, modello, anno o categoria)."
        )

    with SessionLocal() as db:
        stmt = select(Prodotto).distinct()

        if any([marca, modello, anno is not None]):
            stmt = stmt.join(CompatibilitaVeicolo)

        if codice:
            stmt = stmt.where(Prodotto.sku.ilike(f"%{codice.strip()}%"))
        if categoria:
            stmt = stmt.where(Prodotto.categoria == categoria.strip().upper())
        if marca:
            stmt = stmt.where(CompatibilitaVeicolo.marca.ilike(f"%{marca.strip()}%"))
        if modello:
            stmt = stmt.where(CompatibilitaVeicolo.modello.ilike(f"%{modello.strip()}%"))
        if anno is not None:
            stmt = stmt.where(
                CompatibilitaVeicolo.anno_da <= anno,
                CompatibilitaVeicolo.anno_a >= anno,
            )

        prodotti = db.scalars(stmt).all()

        return [
            {
                "sku": p.sku,
                "nome": p.nome,
                "categoria": p.categoria,
                "prezzo_unitario": p.prezzo_unitario,
                "veicoli_compatibili": [
                    f"{v.marca} {v.modello} ({v.anno_da}-{v.anno_a})"
                    for v in p.compatibilita
                ],
            }
            for p in prodotti
        ]


def verifica_giacenza(sku: str, deposito: str | None = None) -> dict:
    """Restituisce la disponibilita a magazzino di un prodotto nei depositi."""
    sku_pulito = sku.strip().upper()

    with SessionLocal() as db:
        prodotto = db.get(Prodotto, sku_pulito)
        if not prodotto:
            raise ValueError(f"Prodotto '{sku_pulito}' non trovato a catalogo.")

        stmt = select(Giacenza).where(Giacenza.sku == sku_pulito)
        if deposito:
            dep = deposito.strip().upper()
            if dep not in ("MILANO", "BOLOGNA"):
                raise ValueError("Deposito non valido. Valori ammessi: MILANO, BOLOGNA.")
            stmt = stmt.where(Giacenza.deposito == dep)

        giacenze = db.scalars(stmt).all()

        return {
            "sku": prodotto.sku,
            "nome": prodotto.nome,
            "prezzo_unitario": prodotto.prezzo_unitario,
            "giacenze": [
                {"deposito": g.deposito, "quantita": g.quantita} for g in giacenze
            ],
        }


def stato_ordine(ordine_id: int) -> dict:
    """Recupera lo stato, il tracking e il dettaglio articoli di un ordine."""
    with SessionLocal() as db:
        ordine = db.get(Ordine, ordine_id)
        if not ordine:
            raise ValueError(f"Ordine con ID {ordine_id} non trovato.")

        return {
            "ordine_id": ordine.id,
            "cliente_id": ordine.cliente_id,
            "cliente_nome": ordine.cliente.ragione_sociale,
            "deposito": ordine.deposito,
            "data_ordine": ordine.data_ordine.strftime("%Y-%m-%d %H:%M"),
            "stato": ordine.stato,
            "codice_tracking": ordine.codice_tracking,
            "totale": ordine.totale,
            "righe": [
                {
                    "sku": r.sku,
                    "quantita": r.quantita,
                    "prezzo_unitario": r.prezzo_unitario,
                }
                for r in ordine.righe
            ],
        }


def storico_pratiche_cliente(cliente_id: int, stato: str | None = None) -> list[dict]:
    """Elenca le pratiche di reso o garanzia di un cliente."""
    with SessionLocal() as db:
        cliente = db.get(Cliente, cliente_id)
        if not cliente:
            raise ValueError(f"Cliente con ID {cliente_id} non trovato.")

        stmt = select(PraticaReso).where(PraticaReso.cliente_id == cliente_id)
        if stato:
            stmt = stmt.where(PraticaReso.stato == stato.strip().upper())

        pratiche = db.scalars(stmt).all()

        return [
            {
                "pratica_id": p.id,
                "ordine_id": p.ordine_id,
                "sku": p.sku,
                "motivo": p.motivo,
                "descrizione": p.descrizione,
                "stato": p.stato,
                "data_apertura": p.data_apertura.strftime("%Y-%m-%d %H:%M"),
            }
            for p in pratiche
        ]


def crea_ordine(
    cliente_id: int,
    righe: list[dict],
    deposito: str,
    richiesta_id: str,
) -> dict:
    """Crea un nuovo ordine e scala la giacenza a magazzino in modo atomico."""
    dep = deposito.strip().upper()
    if dep not in ("MILANO", "BOLOGNA"):
        raise ValueError("Deposito non valido. Valori ammessi: MILANO, BOLOGNA.")
    if not righe:
        raise ValueError("L'ordine deve contenere almeno un articolo.")

    with SessionLocal() as db:
        # Controllo idempotenza: se la richiesta e gia stata eseguita, restituisce l'ordine esistente
        esistente = db.scalar(
            select(Ordine).where(Ordine.richiesta_id == richiesta_id)
        )
        if esistente:
            return {
                "ordine_id": esistente.id,
                "stato": esistente.stato,
                "totale": esistente.totale,
                "nota": "Ordine gia registrato con questa richiesta_id.",
            }

        cliente = db.get(Cliente, cliente_id)
        if not cliente:
            raise ValueError(f"Cliente con ID {cliente_id} inesistente.")

        totale_ordine = 0.0
        righe_da_salvare: list[tuple[Prodotto, Giacenza, int]] = []

        # Verifica preventiva di tutti gli articoli e delle giacenze prima di scrivere
        for item in righe:
            sku = str(item.get("sku", "")).strip().upper()
            qta = int(item.get("quantita", 0))
            if qta <= 0:
                raise ValueError(f"Quantita non valida ({qta}) per '{sku}': deve essere > 0.")

            prodotto = db.get(Prodotto, sku)
            if not prodotto:
                raise ValueError(f"Prodotto '{sku}' non trovato a catalogo.")

            giacenza = db.scalar(
                select(Giacenza).where(Giacenza.sku == sku, Giacenza.deposito == dep)
            )
            disponibili = giacenza.quantita if giacenza else 0
            if giacenza is None or disponibili < qta:
                raise ValueError(
                    f"Giacenza insufficiente per {sku} a {dep} (richiesti: {qta}, disponibili: {disponibili})."
                )

            totale_ordine += prodotto.prezzo_unitario * qta
            righe_da_salvare.append((prodotto, giacenza, qta))

        # Scrittura atomica di testata ordine, righe e aggiornamento magazzino
        nuovo_ordine = Ordine(
            cliente_id=cliente_id,
            deposito=dep,
            stato="IN_LAVORAZIONE",
            totale=round(totale_ordine, 2),
            richiesta_id=richiesta_id,
        )
        db.add(nuovo_ordine)
        db.flush()

        for prodotto, giacenza, qta in righe_da_salvare:
            db.add(
                RigaOrdine(
                    ordine_id=nuovo_ordine.id,
                    sku=prodotto.sku,
                    quantita=qta,
                    prezzo_unitario=prodotto.prezzo_unitario,
                )
            )
            giacenza.quantita -= qta

        db.commit()

        return {
            "ordine_id": nuovo_ordine.id,
            "cliente_id": cliente_id,
            "deposito": dep,
            "stato": nuovo_ordine.stato,
            "totale": nuovo_ordine.totale,
        }


def apri_pratica_reso(
    cliente_id: int,
    ordine_id: int,
    sku: str,
    motivo: str,
    descrizione: str,
    richiesta_id: str,
) -> dict:
    """Apre una pratica di reso o garanzia su un ordine gia consegnato."""
    sku_pulito = sku.strip().upper()
    motivo_pulito = motivo.strip().upper()

    if motivo_pulito not in ("DIFETTOSO", "ERRATO", "DANNEGGIATO"):
        raise ValueError("Motivo non valido. Valori ammessi: DIFETTOSO, ERRATO, DANNEGGIATO.")

    with SessionLocal() as db:
        esistente = db.scalar(
            select(PraticaReso).where(PraticaReso.richiesta_id == richiesta_id)
        )
        if esistente:
            return {
                "pratica_id": esistente.id,
                "stato": esistente.stato,
                "nota": "Pratica gia registrata con questa richiesta_id.",
            }

        ordine = db.get(Ordine, ordine_id)
        if not ordine:
            raise ValueError(f"Ordine con ID {ordine_id} non trovato.")
        if ordine.cliente_id != cliente_id:
            raise ValueError(f"L'ordine {ordine_id} non appartiene al cliente {cliente_id}.")
        if ordine.stato != "CONSEGNATO":
            raise ValueError(
                f"Impossibile aprire reso: l'ordine {ordine_id} e nello stato '{ordine.stato}' (deve essere CONSEGNATO)."
            )

        if not any(r.sku == sku_pulito for r in ordine.righe):
            raise ValueError(f"Il prodotto {sku_pulito} non risulta presente nell'ordine {ordine_id}.")

        pratica = PraticaReso(
            cliente_id=cliente_id,
            ordine_id=ordine_id,
            sku=sku_pulito,
            motivo=motivo_pulito,
            descrizione=descrizione.strip(),
            stato="APERTA",
            richiesta_id=richiesta_id,
        )
        db.add(pratica)
        db.commit()
        db.refresh(pratica)

        return {
            "pratica_id": pratica.id,
            "cliente_id": cliente_id,
            "ordine_id": ordine_id,
            "sku": sku_pulito,
            "motivo": motivo_pulito,
            "stato": pratica.stato,
        }