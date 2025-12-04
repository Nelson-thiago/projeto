from pydantic import BaseModel, Field
from typing import List, Optional

# --- Estrutura das Métricas (Linhas da Tabela) ---
class KPIMetrics(BaseModel):
    prr_total: float = Field(..., description="PRR Total (%)")
    prr_local: float = Field(..., description="PRR Local (%)")
    prr_cskd: float = Field(..., description="PRR CSKD (%)")
    qty_total: int = Field(..., description="Qtd Total de Defeitos")
    qty_local: int = Field(..., description="Qtd Defeitos Locais")
    qty_cskd: int = Field(..., description="Qtd Defeitos CSKD")
    production_qty: int = Field(..., description="Qtd Total de Produção")
    target: int = Field(..., description="Meta de PPM para o período")

# --- Estrutura da Coluna (Período) ---
class KPIColumn(BaseModel):
    key: str = Field(..., description="Chave única (Y1, M1...)")
    label: str = Field(..., description="Rótulo legível")
    metrics: KPIMetrics

# --- Estrutura Completa da Resposta (Dashboard) ---
class KpiDashboardResponse(BaseModel):
    annual: List[KPIColumn] = Field(..., description="Dados acumulados de 2024 e 2025")
    monthly: List[KPIColumn] = Field(..., description="Dados acumulados dos últimos 13 meses")
    weekly: List[KPIColumn] = Field(..., description="Dados acumulados das últimas 6 semanas")
    daily: List[KPIColumn] = Field(..., description="Dados acumulados dos últimos 6 dias")

# --- Estrutura para Exportação de Relatório ---
class DefectDetail(BaseModel):
    date: str = Field(..., description="Data do defeito")
    division: str = Field(..., description="Divisão (ex: ES/HS)")
    part_name_code: str = Field(..., description="Nome/Código da Peça")
    lot_qty: int = Field(..., description="Quantidade do Lote")
    qty_used: int = Field(..., description="Quantidade Usada")
    defect_qty: int = Field(..., description="Quantidade de Defeitos")
    ppm: float = Field(..., description="PPM Calculado")
    defect_description: str = Field(..., description="Descrição do Defeito")
    action: str = Field(..., description="Ação Tomada")
    supplier: str = Field(..., description="Fornecedor")
    image_base64: Optional[str] = Field(None, description="Imagem do defeito em Base64")

class ReportRequest(BaseModel):
    # chart_image_base64: str = Field(..., description="Imagem do gráfico gerado no front-end")
    # kpi_data: KpiDashboardResponse = Field(..., description="Dados da tabela que já estão no front")
    defect_detail: Optional[DefectDetail] = None