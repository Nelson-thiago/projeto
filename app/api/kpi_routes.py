from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.db.database import get_db
from app.schemas.kpi import KpiDashboardResponse, ReportRequest
from app.services import kpi_service, report_service

router = APIRouter(
    prefix="/prr", 
    tags=["PRR"]
)

@router.get(
    "/dashboard", 
    response_model=KpiDashboardResponse,
    summary="Obter dados do Dashboard de PRR",
    description="Retorna todos os dados de KPI calculados e agregados."
)
def get_all_data_prr(db: Session = Depends(get_db)):
    return kpi_service.get_dashboard_data(db)

@router.post(
    "/report/export",
    summary="Exportar Relatório PRR (PDF)",
    description="Recebe imagem do gráfico, dados da planilha e dados voláteis do formulário para gerar PDF."
)
def export_report_prr(
    report_req: ReportRequest,
    db: Session = Depends(get_db)
):
    # 1. O Front envia APENAS os dados voláteis (report_req)
    # 2. O Back busca os dados de KPI do banco AGORA
    kpi_data_fresh = kpi_service.get_dashboard_data(db)
    
    # 3. Gera o PDF unindo (Dados do Banco + Dados do Formulário)
    return report_service.generate_report_file(report_req, kpi_data_fresh)