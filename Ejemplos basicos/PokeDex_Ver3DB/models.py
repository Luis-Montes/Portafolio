from sqlalchemy import Column, Integer, String, ForeignKey
from sqlalchemy.orm import relationship
from database import Base, engine

class Entrenador(Base):
    __tablename__ = "entrenadores"

    id = Column(Integer, primary_key=True, index=True)
    username = Column(String(50), unique=True, index=True)
    password_hash = Column(String(255), nullable=False)

    pokemones = relationship("Pokemon", back_populates="dueno")

class Pokemon(Base):
    __tablename__ = "pokemones"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(50), nullable=False)
    height = Column(Integer, nullable=False)
    weight = Column(Integer, nullable=False)

    types = Column(String(100), nullable=False)

    entrenador_id = Column(Integer, ForeignKey("entrenadores.id"), nullable=False)

    dueno = relationship("Entrenador", back_populates="pokemones")


Base.metadata.create_all(bind=engine)