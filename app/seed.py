from app.db.database import SessionLocal, engine, Base
from app.model.models import DimOrganization, FactKpiProduction, FactDefect
from datetime import datetime, timedelta
import random

Base.metadata.create_all(bind=engine)
db = SessionLocal()

try:
    if db.query(DimOrganization).count() == 0:
        print("Populando Dimensões...")
        org_nw7 = DimOrganization(Name_Org="NW7")
        db.add(org_nw7)
        db.commit()
        
        org_id = org_nw7.id
        start_date = datetime(2024, 1, 1)
        end_date = datetime.now()
        curr = start_date
        
        prods = []
        defs = []
        
        while curr <= end_date:
            if curr.weekday() < 5:
                prods.append(FactKpiProduction(id_Org=org_id, date=curr, production_qty=random.randint(1500, 2500)))
                
                if random.random() < 0.7:
                    for _ in range(random.randint(1, 8)):
                        origin = "Local" if random.random() > 0.3 else "CSKD"
                        defs.append(FactDefect(
                            status="Complete",
                            work_date=curr,
                            id_org=org_id,
                            origin=origin,
                            defect=random.randint(0, 1),
                            manufacturing=random.randint(0, 1)
                        ))
            curr += timedelta(days=1)
            
        db.add_all(prods)
        db.add_all(defs)
        db.commit()
        print("Dados populados.")
finally:
    db.close()
