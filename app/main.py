from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.db.database import Base, engine
from app.api import kpi_routes

# Cria as tabelas (para dev)
Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="KPI Dashboard API",
    description="API para gestão de KPIs Industriais (PRR).",
    version="1.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Inclui o router do PRR com prefixo /api (Rota final: /api/prr/dashboard)
app.include_router(kpi_routes.router, prefix="/api")

@app.get("/", tags=["Health Check"])
def read_root():
    return {"message": "Bem-vindo à API de KPI Industrial"}
