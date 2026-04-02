from fastapi import FastAPI, HTTPException, Depends
from sqlalchemy import create_engine, Column, Integer, String, Float, ForeignKey, DateTime, Boolean, func
from sqlalchemy.orm import sessionmaker, Session, relationship, declarative_base
from pydantic import BaseModel, EmailStr
from typing import Optional, List
from dotenv import load_dotenv
import os
from datetime import datetime, timezone

load_dotenv()
DB_URI = os.getenv("DB_URI")

app = FastAPI(title="CRUD FastAPI - SQLAlchemy")

engine = create_engine(f"{DB_URI}")
SessionLocal = sessionmaker(autocommit = False, autoflush=False, bind=engine)
Base = declarative_base()

class Clientes(Base):
    __tablename__ = "clientes"
    id = Column(Integer, primary_key=True, index=True)
    nombre = Column(String, nullable=False)
    email = Column(String, unique=True, nullable=False)
    tipo = Column(String, nullable=False)

    cotizaciones = relationship("Cotizaciones", back_populates="cliente", cascade="all, delete-orphan")

class Vehiculos(Base):
    __tablename__ = "vehiculos"
    id = Column(Integer, primary_key=True, index=True)
    marca = Column(String, nullable=False)
    modelo = Column(String, nullable=False)
    anio = Column(Integer, nullable=False)
    precio = Column(Float, nullable=False)
    activo = Column(Boolean, nullable=False, default=True)

    cotizaciones = relationship("Cotizaciones", back_populates="vehiculo")

class Cotizaciones(Base):
    __tablename__ = "cotizaciones"
    id = Column(Integer, primary_key=True, index=True)
    cliente_id = Column(Integer, ForeignKey("clientes.id", ondelete="CASCADE"), nullable=False)
    vehiculo_id = Column(Integer, ForeignKey("vehiculos.id"), nullable=False)
    precio_final = Column(Float, nullable = False)
    fecha = Column(DateTime, default = datetime.now(timezone.utc))

    cliente = relationship("Clientes", back_populates="cotizaciones")
    vehiculo = relationship("Vehiculos", back_populates="cotizaciones")

Base.metadata.create_all(engine)

class CrearCliente(BaseModel):
    nombre:str
    email:EmailStr
    tipo:str

class ModificarCliente(BaseModel):
    email:Optional[EmailStr]
    tipo:Optional[str]

class ClienteResponse(BaseModel):
    id:int
    nombre:str
    email:str
    tipo:str

    class Config:
        from_attributes = True

class CrearVehiculo(BaseModel):
    marca:str
    modelo:str
    anio:int
    precio:float

class ModificarVehiculo(BaseModel):
    precio:float

class DesactivarVehiculo(BaseModel):
    activo:bool

class VehiculoResponse(BaseModel):
    id:int
    marca:str
    modelo:str
    anio:int
    precio:float 
    activo:bool

    class Config:
        from_attributes = True

class CrearCotizacion(BaseModel):
    cliente_id:int
    vehiculo_id:int

class CotizacionResponse(BaseModel):
    id:int
    cliente_id:int
    vehiculo_id:int
    precio_final:float
    fecha:datetime

    class Config:
        from_attributes = True

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

get_db()

@app.get("/")
def home():
    return {"message":"CRUD FastAPI - SQLAlchemy"}

@app.post("/clientes/crear", response_model=ClienteResponse)
def crear_cliente(cliente: CrearCliente, db: Session = Depends(get_db)):
    cliente_existente = db.query(Clientes).filter(Clientes.email == cliente.email).first()
    if cliente_existente:    
        raise HTTPException(status_code=400, detail="Ya existe un cliente con ese email...")
    nuevo_cliente = Clientes(**cliente.model_dump())
    db.add(nuevo_cliente)
    db.commit()
    db.refresh(nuevo_cliente)
    return nuevo_cliente

@app.get("/clientes/{cliente_id}", response_model=ClienteResponse)
def get_cliente(cliente_id:int, db: Session = Depends(get_db)):
    cliente = db.query(Clientes).filter(Clientes.id == cliente_id).first()
    if not cliente:
        raise HTTPException(status_code=404, detail="Cliente no encontrado...")
    return cliente

@app.get("/clientes/", response_model=List[ClienteResponse])
def get_clientes(db: Session = Depends(get_db)):
    return db.query(Clientes).all()

@app.patch("/clientes/modificar/{cliente_id}", response_model=ClienteResponse)
def modificar_cliente(cliente_id:int, cliente: ModificarCliente, db:Session=Depends(get_db)):
    cliente_existente = db.query(Clientes).filter(Clientes.id == cliente_id).first()
    if not cliente_existente:
        raise HTTPException(status_code=404, detail="Cliente no encontrado...")
    
    datos = cliente.model_dump(exclude_unset=True)

    if "email" in datos:
        existe = db.query(Clientes).filter(Clientes.email == datos["email"]).first()
        if existe and existe.id != cliente_id:
            raise HTTPException(status_code=400, detail="Ya existe un cliente con ese email...")

    for clave, valor in datos.items():
        setattr(cliente_existente, clave, valor)

    db.commit()
    db.refresh(cliente_existente)
    return cliente_existente

@app.delete("/clientes/eliminar/{cliente_id}")
def eliminar_cliente(cliente_id:int, db:Session=Depends(get_db)):
    cliente_existente = db.query(Clientes).filter(Clientes.id == cliente_id).first()
    if not cliente_existente:
        raise HTTPException(status_code=404, detail="Cliente no encontrado...")
    db.delete(cliente_existente)
    db.commit()
    db.refresh(cliente_existente)
    return{"message":"Cliente eliminado..."}

@app.post("/vehiculos/crear", response_model=VehiculoResponse)
def crear_vehiculo(vehiculo: CrearVehiculo, db:Session=Depends(get_db)):
    marca = vehiculo.marca.strip().lower()
    modelo = vehiculo.modelo.strip().lower()
    anio = vehiculo.anio
    vehiculo_existente = db.query(Vehiculos).filter(
        func.lower(Vehiculos.marca) == marca,
        func.lower(Vehiculos.modelo) == modelo,
        Vehiculos.anio == anio
    ).first()
    if vehiculo_existente:
        raise HTTPException(status_code=400, detail="El vehiculo ya existe...")
    if vehiculo.precio <= 0:
        raise HTTPException(status_code=400,detail="El precio debe ser mayor a 0")
    nuevo_vehiculo = Vehiculos(**vehiculo.model_dump())
    db.add(nuevo_vehiculo)
    db.commit()
    db.refresh(nuevo_vehiculo)
    return nuevo_vehiculo

@app.get("/vehiculos/{vehiculo_id}", response_model=VehiculoResponse)
def get_vehiculo(vehiculo_id:int, db: Session = Depends(get_db)):
    vehiculo = db.query(Vehiculos).filter(Vehiculos.id == vehiculo_id).first()
    if not vehiculo:
        raise HTTPException(status_code=404, detail="Vehiculo no encontrado...")
    return vehiculo

@app.get("/vehiculos/", response_model=List[VehiculoResponse])
def get_vehiculos(db: Session = Depends(get_db)):
    return db.query(Vehiculos).all()

@app.patch("/vehiculos/modificar/{vehiculo_id}", response_model=VehiculoResponse)
def modificar_vehiculo(vehiculo_id:int, vehiculo: ModificarVehiculo, db:Session=Depends(get_db)):
    vehiculo_existente = db.query(Vehiculos).filter(Vehiculos.id == vehiculo_id).first()
    if not vehiculo_existente:
        raise HTTPException(status_code=404, detail="Vehiculo no encontrado...")
    if vehiculo.precio <= 0:
        raise HTTPException(status_code=400, detail="El precio debe ser mayor a 0")

    vehiculo_existente.precio = vehiculo.precio
    db.commit()
    db.refresh(vehiculo_existente)
    return vehiculo_existente

@app.patch("/vehiculos/desactivar/{vehiculo_id}")
def desactivar_vehiculo(vehiculo_id:int, vehiculo: DesactivarVehiculo, db:Session=Depends(get_db)):
    vehiculo_existente = db.query(Vehiculos).filter(Vehiculos.id == vehiculo_id).first()
    if not vehiculo_existente:
        raise HTTPException(status_code=404, detail="Vehiculo no encontrado...")
    vehiculo_existente.activo = vehiculo.activo
    db.commit()
    db.refresh(vehiculo_existente)
    return vehiculo_existente
    

@app.post("/cotizaciones/crear", response_model=CotizacionResponse)
def crear_cotizacion(cotizacion: CrearCotizacion, db: Session = Depends(get_db)):
    cliente = db.query(Clientes).filter(Clientes.id == cotizacion.cliente_id).first()
    vehiculo = db.query(Vehiculos).filter(Vehiculos.id == cotizacion.vehiculo_id).first()

    if not cliente or not vehiculo:
        raise HTTPException(status_code=404, detail="Cliente o vehículo no encontrado...")
    if not vehiculo.activo:
        raise HTTPException(status_code=404, detail="Vehículo inactivo...")

    descuentos = {
        "regular": 0.05,
        "frecuente": 0.15,
        "premium": 0.25
    }

    descuento = descuentos.get(cliente.tipo, 0)
    precio_final = vehiculo.precio * (1 - descuento)

    nueva_cotizacion = Cotizaciones(cliente_id=cliente.id, vehiculo_id=vehiculo.id, precio_final=precio_final)
    db.add(nueva_cotizacion)
    db.commit()
    db.refresh(nueva_cotizacion)
    return nueva_cotizacion

@app.get("/cotizaciones/cliente", response_model=List[CotizacionResponse])
def get_cotizaciones_cliente(cliente_id: int, db: Session = Depends(get_db)):
    cotizaciones = db.query(Cotizaciones).filter(Cotizaciones.cliente_id == cliente_id).all()
    if not cotizaciones:
        raise HTTPException(status_code=404, detail="No se encontraron cotizaciones para este cliente")
    return cotizaciones

@app.get("/cotizaciones/vehiculo", response_model=List[CotizacionResponse])
def get_cotizaciones_vehiculo(vehiculo_id: int, db: Session = Depends(get_db)):
    cotizaciones = db.query(Cotizaciones).filter(Cotizaciones.vehiculo_id == vehiculo_id).all()
    if not cotizaciones:
        raise HTTPException(status_code=404, detail="No se encontraron cotizaciones para este vehiculo")
    return cotizaciones