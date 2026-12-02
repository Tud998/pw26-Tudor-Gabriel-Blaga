from pathlib import Path
from sqlalchemy import create_engine, event
from sqlalchemy.engine import Engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker

# Risale di due livelli da backend/database.py fino alla cartella principale del progetto
BASE_DIR = Path(__file__).resolve().parent.parent
DB_PATH = BASE_DIR / "data" / "autoricambi.db"
DATABASE_URL = f"sqlite:///{DB_PATH}"


@event.listens_for(Engine, "connect")
def set_sqlite_pragma(dbapi_connection, connection_record):
    """Attiva i vincoli tra tabelle e la modalita WAL ogni volta che SQLite si apre."""
    cursor = dbapi_connection.cursor()
    cursor.execute("PRAGMA foreign_keys=ON")
    cursor.execute("PRAGMA journal_mode=WAL")
    cursor.close()


# Motore di connessione e fabbrica delle sessioni di lavoro sul database
engine = create_engine(DATABASE_URL, echo=False)
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)


class Base(DeclarativeBase):
    """Classe madre da cui erediteranno tutte le tabelle."""
    pass


def init_db() -> None:
    """Crea la cartella data/ e genera tutte le tabelle se non esistono ancora."""
    from backend import models  # Importa i modelli per registrarli in Base

    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    Base.metadata.create_all(bind=engine)
    