from datetime import datetime
from sqlalchemy import (
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship
from backend.database import Base


class Cliente(Base):
    __tablename__ = "clienti"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    ragione_sociale: Mapped[str] = mapped_column(String(120), nullable=False, index=True)
    partita_iva: Mapped[str] = mapped_column(String(20), unique=True, nullable=False)
    email: Mapped[str] = mapped_column(String(120), nullable=False)
    telefono: Mapped[str] = mapped_column(String(30), nullable=False)
    citta: Mapped[str] = mapped_column(String(80), nullable=False)

    ordini: Mapped[list["Ordine"]] = relationship(back_populates="cliente")
    pratiche_reso: Mapped[list["PraticaReso"]] = relationship(back_populates="cliente")


class Prodotto(Base):
    __tablename__ = "prodotti"

    sku: Mapped[str] = mapped_column(String(20), primary_key=True)
    nome: Mapped[str] = mapped_column(String(150), nullable=False)
    categoria: Mapped[str] = mapped_column(String(50), nullable=False, index=True)
    prezzo_unitario: Mapped[float] = mapped_column(Float, nullable=False)

    compatibilita: Mapped[list["CompatibilitaVeicolo"]] = relationship(back_populates="prodotto")
    giacenze: Mapped[list["Giacenza"]] = relationship(back_populates="prodotto")


class CompatibilitaVeicolo(Base):
    __tablename__ = "compatibilita_veicoli"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    sku: Mapped[str] = mapped_column(ForeignKey("prodotti.sku"), nullable=False, index=True)
    marca: Mapped[str] = mapped_column(String(50), nullable=False)
    modello: Mapped[str] = mapped_column(String(50), nullable=False)
    anno_da: Mapped[int] = mapped_column(Integer, nullable=False)
    anno_a: Mapped[int] = mapped_column(Integer, nullable=False)

    prodotto: Mapped["Prodotto"] = relationship(back_populates="compatibilita")


class Giacenza(Base):
    __tablename__ = "giacenze"
    # Impedisce di avere due righe duplicate per lo stesso prodotto nello stesso deposito
    __table_args__ = (UniqueConstraint("sku", "deposito", name="uq_sku_deposito"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    sku: Mapped[str] = mapped_column(ForeignKey("prodotti.sku"), nullable=False)
    deposito: Mapped[str] = mapped_column(String(20), nullable=False)  # MILANO | BOLOGNA
    quantita: Mapped[int] = mapped_column(Integer, nullable=False, default=0)

    prodotto: Mapped["Prodotto"] = relationship(back_populates="giacenze")


class Ordine(Base):
    __tablename__ = "ordini"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    cliente_id: Mapped[int] = mapped_column(ForeignKey("clienti.id"), nullable=False, index=True)
    deposito: Mapped[str] = mapped_column(String(20), nullable=False)
    data_ordine: Mapped[datetime] = mapped_column(DateTime, default=datetime.now, nullable=False)
    stato: Mapped[str] = mapped_column(String(30), nullable=False)  # IN_LAVORAZIONE | SPEDITO | CONSEGNATO
    codice_tracking: Mapped[str | None] = mapped_column(String(50), nullable=True)
    totale: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    richiesta_id: Mapped[str | None] = mapped_column(String(64), unique=True, nullable=True)

    cliente: Mapped["Cliente"] = relationship(back_populates="ordini")
    righe: Mapped[list["RigaOrdine"]] = relationship(back_populates="ordine")


class RigaOrdine(Base):
    __tablename__ = "righe_ordine"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    ordine_id: Mapped[int] = mapped_column(ForeignKey("ordini.id"), nullable=False)
    sku: Mapped[str] = mapped_column(ForeignKey("prodotti.sku"), nullable=False)
    quantita: Mapped[int] = mapped_column(Integer, nullable=False)
    prezzo_unitario: Mapped[float] = mapped_column(Float, nullable=False)

    ordine: Mapped["Ordine"] = relationship(back_populates="righe")


class PraticaReso(Base):
    __tablename__ = "pratiche_reso"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    cliente_id: Mapped[int] = mapped_column(ForeignKey("clienti.id"), nullable=False, index=True)
    ordine_id: Mapped[int] = mapped_column(ForeignKey("ordini.id"), nullable=False)
    sku: Mapped[str] = mapped_column(ForeignKey("prodotti.sku"), nullable=False)
    motivo: Mapped[str] = mapped_column(String(30), nullable=False)  # DIFETTOSO | ERRATO | DANNEGGIATO
    descrizione: Mapped[str] = mapped_column(Text, nullable=False)
    stato: Mapped[str] = mapped_column(String(30), nullable=False, default="APERTA")
    data_apertura: Mapped[datetime] = mapped_column(DateTime, default=datetime.now, nullable=False)
    richiesta_id: Mapped[str | None] = mapped_column(String(64), unique=True, nullable=True)

    cliente: Mapped["Cliente"] = relationship(back_populates="pratiche_reso")