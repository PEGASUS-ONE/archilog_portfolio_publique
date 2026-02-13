import uuid
from sqlalchemy import create_engine, MetaData, Table, Column, String, Float
from sqlalchemy.dialects.sqlite import TEXT
from sqlalchemy.sql import select, update, delete
from dataclasses import dataclass
from archilog import config

# Configuration bd
db_url = "data.db"

engine = create_engine(config.DATABASE_URL, echo=config.DEBUG)
metadata = MetaData()


# Définition de la table entries
entries_table = Table(
    "entries", metadata,
    Column("id", TEXT, primary_key=True, default=lambda: uuid.uuid4().hex),
    Column("name", String, nullable=False),
    Column("amount", Float, nullable=False),
    Column("category", String, nullable=True)
)

# Création de la table dans la base de données elle-même
def init_db():
    with engine.begin() as conn:
        metadata.create_all(conn)

# Initialisation de la base de données
init_db()

@dataclass
class Entry:
    id: uuid.UUID
    name: str
    amount: float
    category: str | None

    @classmethod
    def from_db(cls, id: str, name: str, amount: float, category: str | None):
        return cls(uuid.UUID(id), name, amount, category)

# Création d'une entrée
def create_entry(name: str, amount: float, category: str | None = None) -> None:
    stmt = entries_table.insert().values(id=uuid.uuid4().hex, name=name, amount=amount, category=category)
    with engine.begin() as conn:
        conn.execute(stmt)

# Récupération et affichage d'une entrée par ID
def get_entry(id: uuid.UUID) -> Entry:
    stmt = select(entries_table).where(entries_table.c.id == id.hex)
    with engine.begin() as conn:
        result = conn.execute(stmt).fetchone()
        if result:
            return Entry.from_db(*result)
        else:
            raise Exception("Entry not found")

# Récupération de toutes les entrées
def get_all_entries() -> list[Entry]:
    stmt = select(entries_table)
    with engine.begin() as conn:
        results = conn.execute(stmt).fetchall()
        return [Entry.from_db(*r) for r in results]

# Mise à jour d'une entrée
def update_entry(id: uuid.UUID, name: str, amount: float, category: str | None) -> None:
    stmt = update(entries_table).where(entries_table.c.id == id.hex).values(name=name, amount=amount, category=category)
    with engine.begin() as conn:
        conn.execute(stmt)

# Suppression d'une entrée par ID
def delete_entry(id: uuid.UUID) -> None:
    stmt = delete(entries_table).where(entries_table.c.id == id.hex)
    with engine.begin() as conn:
        conn.execute(stmt)
