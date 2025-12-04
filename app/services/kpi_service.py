from sqlalchemy.orm import Session
from sqlalchemy import func, case
from app.model.models import FactKpiProduction, FactDefect
from app.schemas.kpi import KpiDashboardResponse, KPIColumn, KPIMetrics
from datetime import date, timedelta, datetime
from dateutil.relativedelta import relativedelta

def calculate_prr(defects: int, production: int) -> float:
    if production == 0: return 0.0
    return round((defects / production) * 1000000, 0)

def get_target_for_period(label: str) -> int:
    if '2024' in label: return 703
    if '2025' in label: return 668
    return 668

def get_aggregated_data(db: Session, start_date: date, end_date: date, 
                        group_format_sqlite: str, group_format_postgres: str, 
                        key_prefix: str, period_type: str, limit: int = None):
    
    is_sqlite = 'sqlite' in str(db.bind.url)
    
    if is_sqlite:
        period_prod = func.strftime(group_format_sqlite, FactKpiProduction.date).label('period')
        period_def = func.strftime(group_format_sqlite, FactDefect.work_date).label('period')
    else:
        period_prod = func.to_char(FactKpiProduction.date, group_format_postgres).label('period')
        period_def = func.to_char(FactDefect.work_date, group_format_postgres).label('period')

    # Queries
    prod_query = db.query(
        period_prod,
        func.sum(FactKpiProduction.production_qty).label('total_production')
    ).filter(FactKpiProduction.date >= start_date, FactKpiProduction.date <= end_date).group_by(period_prod).subquery()

    defect_query = db.query(
        period_def,
        func.sum(FactDefect.total_defects).label('total_qty'),
        func.sum(case((FactDefect.origin_type == 'Local', FactDefect.total_defects), else_=0)).label('local_qty'),
        func.sum(case((FactDefect.origin_type.in_(['CSKD', 'International']), FactDefect.total_defects), else_=0)).label('cskd_qty')
    ).filter(FactDefect.status == 'Complete', FactDefect.work_date >= start_date, FactDefect.work_date <= end_date).group_by(period_def).subquery()

    results = db.query(
        prod_query.c.period,
        prod_query.c.total_production,
        func.coalesce(defect_query.c.total_qty, 0).label('total_defects'),
        func.coalesce(defect_query.c.local_qty, 0).label('local_defects'),
        func.coalesce(defect_query.c.cskd_qty, 0).label('cskd_defects')
    ).outerjoin(
        defect_query, prod_query.c.period == defect_query.c.period
    ).order_by(prod_query.c.period.desc()).all()

    # Transforma resultados em dicionário para acesso rápido
    data_map = {str(row.period): row for row in results}
    columns = []
    
    # Define a quantidade de colunas
    count = limit if limit else (2 if period_type == 'annual' else 13)

    # Gera os períodos cronológicos (do mais antigo para o mais recente)
    # Mas para iterar de trás pra frente (hoje -> passado), usamos range e depois invertemos
    generated_periods = []
    
    current = end_date
    
    for i in range(count):
        dt = current
        display_label = ""
        db_key = ""

        if period_type == 'annual':
            # Y1 = Ano Passado, Y2 = Ano Atual (se count=2)
            # Lógica: vamos gerar labels cronológicos.
            # Se hoje é 2025, i=0 -> 2025, i=1 -> 2024
            target_year = current.year - i
            db_key = str(target_year)
            display_label = str(target_year)
            
        elif period_type == 'monthly':
            # Mês
            target_date = current - relativedelta(months=i)
            db_key = target_date.strftime('%Y-%m')
            display_label = target_date.strftime('%Y-%m')
            
        elif period_type == 'weekly':
            # Semana ISO
            target_date = current - timedelta(weeks=i)
            # Formato do banco para busca
            # SQLite %W (00-53), Postgres IYYY-IW
            # Vamos assumir que o banco retorna algo como '2025-48'
            # Para simplificar a lógica visual: pegamos o numero da semana
            week_num = target_date.strftime('%V') # ISO week number
            db_key = target_date.strftime('%Y-%W') # Chave do banco (ajustar se Postgres usar IW)
            display_label = f"W{int(week_num)}"
            
        elif period_type == 'daily':
            # Dia
            target_date = current - timedelta(days=i)
            db_key = target_date.strftime('%Y-%m-%d')
            display_label = f"D{target_date.day}" # D30, D01...

        generated_periods.append({'db_key': db_key, 'label': display_label})

    # Inverte para ficar cronológico (Esq -> Dir: Antigo -> Novo)
    generated_periods.reverse()

    for i, p in enumerate(generated_periods):
        row = data_map.get(p['db_key'])
        
        if row:
            prod = row.total_production or 0
            qty_tot = row.total_defects
            qty_loc = row.local_defects
            qty_cskd = row.cskd_defects
        else:
            prod = 0
            qty_tot = 0
            qty_loc = 0
            qty_cskd = 0

        target_val = get_target_for_period(p['db_key']) # Usa a chave completa (data) para decidir o target

        metrics = KPIMetrics(
            qty_total=qty_tot,
            qty_local=qty_loc,
            qty_cskd=qty_cskd,
            production_qty=prod,
            target=target_val,
            prr_total=calculate_prr(qty_tot, prod),
            prr_local=calculate_prr(qty_loc, prod),
            prr_cskd=calculate_prr(qty_cskd, prod)
        )
        
        key_val = f"{key_prefix}{i+1}" 
        columns.append(KPIColumn(key=key_val, label=p['label'], metrics=metrics))
        
    return columns

def get_dashboard_data(db: Session) -> KpiDashboardResponse:
    today = date.today()
    # today = date(2025, 12, 5) # Para teste, descomentar se quiser simular futuro
    start_2024 = date(2024, 1, 1)
    
    # 1. Anual
    annual = get_aggregated_data(db, start_2024, today, '%Y', 'YYYY', 'Y', 'annual', limit=2)

    # 2. Mensal (13 meses)
    monthly = get_aggregated_data(db, today - relativedelta(months=12), today, '%Y-%m', 'YYYY-MM', 'M', 'monthly', limit=13)

    # 3. Semanal (6 semanas)
    # Nota: %W no SQLite começa em 00. ISO é %V (não nativo em sqlite antigo).
    # Se os dados no banco foram salvos com datas reais, o agrupamento funciona.
    weekly = get_aggregated_data(db, today - timedelta(weeks=5), today, '%Y-%W', 'IYYY-IW', 'W', 'weekly', limit=6)

    # 4. Diário (6 dias)
    daily = get_aggregated_data(db, today - timedelta(days=5), today, '%Y-%m-%d', 'YYYY-MM-DD', 'D', 'daily', limit=6)

    return KpiDashboardResponse(
        annual=annual,
        monthly=monthly,
        weekly=weekly,
        daily=daily
    )