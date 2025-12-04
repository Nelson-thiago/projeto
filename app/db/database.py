import os
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, DeclarativeBase, Session

# --- CONFIGURAÇÃO DO BANCO ---
# Se você quiser usar o seu arquivo SQLite já existente:
# 1. Coloque o arquivo 'prr_quality.db' dentro da pasta 'app/db/'
# 2. Use a URL abaixo:
DB_DIRECTORY = "./app/db"
DATABASE_URL = f"sqlite:///{DB_DIRECTORY}/prr_quality.db"

# Se for usar Postgres, descomente a linha abaixo:
# DATABASE_URL = os.getenv("DATABASE_URL", "postgresql://user:pass@localhost/db")

os.makedirs(DB_DIRECTORY, exist_ok=True)

# check_same_thread=False é necessário apenas para SQLite
connect_args = {"check_same_thread": False} if "sqlite" in DATABASE_URL else {}

engine = create_engine(
    DATABASE_URL, 
    echo=False, # Mude para True se quiser ver os SQLs no terminal
    future=True,
    connect_args=connect_args
)

SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)

class Base(DeclarativeBase):
    pass

def get_db():
    db: Session = SessionLocal()
    try:
        yield db
    finally:
        db.close()