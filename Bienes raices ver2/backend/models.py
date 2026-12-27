from sqlalchemy import Column, Integer, String, ForeignKey, DateTime, Numeric
from sqlalchemy.orm import relationship
from database import Base, engine
from datetime import datetime, timezone

class Usuario(Base):
    __tablename__ = "usuarios"

    id = Column(Integer, primary_key=True, index=True)
    nombre = Column(String(100), nullable=False)
    apellido = Column(String(100), nullable=False)
    email = Column(String(150), unique=True, index=True, nullable=False)
    password_hash = Column(String(255), nullable=False)
    rol = Column(String(20), nullable=False) 
    telefono = Column(String(20), nullable=True)
    direccion = Column(String(200), nullable=True)

    __mapper_args__ = {
        "polymorphic_identity": "usuario",
        "polymorphic_on": rol,
    }



class Vendedor(Usuario):
    __mapper_args__ ={"polymorphic_identity": "vendedor"}

    def a_diccionario(self):
        return {
            "id": self.id,
            "nombre": self.nombre,
            "apellido": self.apellido,
            "email": self.email,
            "telefono": self.telefono,
            "rol": self.rol
        }



class Cliente(Usuario):
    __mapper_args__ = {"polymorphic_identity": "cliente"}

    def a_diccionario(self):
        return {
            "id": self.id,
            "nombre": self.nombre,
            "apellido": self.apellido,
            "email": self.email,
            "telefono": self.telefono,
            "direccion": self.direccion,
            "rol": self.rol
        }



class Propiedad(Base):
    __tablename__ = "propiedades"

    id = Column(Integer, primary_key=True, index=True)
    titulo = Column(String(45), nullable=False)
    precio = Column(Numeric(12,2), nullable=False)
    imagen = Column(String(200), nullable=True)
    descripcion = Column(String(250), nullable=True)
    habitaciones = Column(Integer, nullable=True)
    wc = Column(Integer, nullable=True)
    estacionamientos = Column(Integer, nullable=True)
    creado = Column(DateTime, default=lambda: datetime.now(timezone.utc))

    vendedor_id = Column(Integer, ForeignKey("usuarios.id"), nullable=False)
    vendedor = relationship("Usuario", foreign_keys=[vendedor_id])