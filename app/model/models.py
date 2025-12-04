from sqlalchemy import Column, Integer, String, Float, DateTime, ForeignKey, DECIMAL, TEXT
from sqlalchemy.orm import relationship, column_property
from sqlalchemy.sql import func
from app.db.database import Base

class DimOrganization(Base):
    __tablename__ = 'dim_Organization'
    id = Column(Integer, primary_key=True, autoincrement=True)
    Name_Org = Column(String(3), unique=True)

class DimProductionLine(Base):
    __tablename__ = 'dim_ProductionLine'
    id = Column(Integer, primary_key=True, autoincrement=True)
    Name_Line = Column(String(3), unique=True)

class DimShop(Base):
    __tablename__ = 'dim_Shop'
    id = Column(Integer, primary_key=True, autoincrement=True)
    Shop_Type = Column(String(16), unique=True)

class FactKpiProduction(Base):
    __tablename__ = 'fact_kpi_Production'
    id = Column(Integer, primary_key=True, autoincrement=True)
    id_Org = Column(Integer, ForeignKey('dim_Organization.id'))
    date = Column(DateTime)
    plan_qty = Column(Integer)
    production_qty = Column(Integer)

    organization = relationship("DimOrganization")

class FactDefect(Base):
    __tablename__ = 'fact_Defect'
    id = Column(Integer, primary_key=True, autoincrement=True)
    
    status = Column(String(50))
    work_date = Column(DateTime)
    complete_date = Column(DateTime)
    
    id_org = Column(Integer, ForeignKey('dim_Organization.id'))
    id_shop = Column(Integer, ForeignKey('dim_Shop.id'))
    id_line = Column(Integer, ForeignKey('dim_ProductionLine.id'))
    
    origin_type = Column(String(20)) 
    
    model = Column(String(100))
    defect_symptom = Column(TEXT)
    
    defect = Column(Integer, default=0)
    manufacturing = Column(Integer, default=0)
    
    organization = relationship("DimOrganization")
    shop = relationship("DimShop")
    line = relationship("DimProductionLine")

    total_defects = column_property(
        func.coalesce(defect, 0) + func.coalesce(manufacturing, 0)
    )