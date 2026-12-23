from sqlalchemy import Column, Integer, String, ForeignKey, DateTime
from sqlalchemy.orm import relationship
from database import Base, engine

class Usuario(Base):
    __tablename__ = "usuarios"

    id = Column(Integer, primary_key=True, index=True)
    nombre = Column(String(100), nullable=False)
    apellido = Column(String(100), nullable=False)
    email = Column(String(150), unique=True, index=True, nullable=False)
    password_hash = Column(String(255), nullable=False)
    rol = Column(String(20), nullable=False) 
    telefono = Column(String(20), nullable=True)

    edad = Column(Integer, nullable=True)
    genero = Column(String(20), nullable=True)
    direccion = Column(String(200), nullable=True)
    especialidad = Column(String(100), nullable=True)

    __mapper_args__ = {
        "polymorphic_identity": "usuario",
        "polymorphic_on": rol,
    }

class Doctor(Usuario):
    __mapper_args__ = {"polymorphic_identity": "doctor"}
    def a_diccionario(self):
        return {
            "id": self.id,
            "nombre": self.nombre,
            "apellido": self.apellido,
            "email": self.email,
            "especialidad": self.especialidad,
            "telefono": self.telefono,
            "rol": self.rol
        }


class Paciente(Usuario):
    __mapper_args__ = {"polymorphic_identity": "paciente"}
    def a_diccionario(self):
        return {
            "id": self.id,
            "nombre": self.nombre,
            "apellido": self.apellido,
            "email": self.email,
            "edad": self.edad,
            "genero": self.genero,
            "direccion": self.direccion,
            "telefono": self.telefono,
            "rol": self.rol
        }

class Secretaria(Usuario):
    __mapper_args__ = {"polymorphic_identity": "secretaria"}
    def a_diccionario(self):
        return {
            "id": self.id,
            "nombre": self.nombre,
            "apellido": self.apellido,
            "email": self.email,
            "telefono": self.telefono,
            "rol": self.rol
        }


class Medicamento(Base):
    __tablename__ = "medicamentos"

    id = Column(Integer, primary_key=True, index=True)
    nombre = Column(String(100), nullable=False)
    descripcion = Column(String(255), nullable=True)

    prescripciones = relationship("Prescripcion", back_populates="medicamento")


class Cita(Base):
    __tablename__ = "citas"

    id = Column(Integer, primary_key=True, index=True)
    id_paciente = Column(Integer, ForeignKey("usuarios.id"), nullable=False)
    id_doctor = Column(Integer, ForeignKey("usuarios.id"), nullable=False)
    fecha_hora = Column(DateTime, nullable=False)
    motivo = Column(String(255), nullable=False)
    estado = Column(String(20), default="pendiente")

    paciente = relationship("Usuario", foreign_keys=[id_paciente])
    doctor = relationship("Usuario", foreign_keys=[id_doctor])


class HistorialMedico(Base):
    __tablename__ = "historiales_medicos"

    id = Column(Integer, primary_key=True, index=True)
    id_paciente = Column(Integer, ForeignKey("usuarios.id"), nullable=False)
    id_doctor = Column(Integer, ForeignKey("usuarios.id"), nullable=False)
    fecha = Column(DateTime, nullable=False)
    diagnostico = Column(String(500), nullable=False)
    tratamiento = Column(String(500), nullable=False)

    paciente = relationship("Usuario", foreign_keys=[id_paciente])
    doctor = relationship("Usuario", foreign_keys=[id_doctor])
    prescripciones = relationship("Prescripcion", back_populates="historial")



class Prescripcion(Base):
    __tablename__ = "prescripciones"

    id = Column(Integer, primary_key=True, index=True)
    id_historial = Column(Integer, ForeignKey("historiales_medicos.id"), nullable=False)
    id_medicamento = Column(Integer, ForeignKey("medicamentos.id"), nullable=False)
    dosis = Column(String(100), nullable=False)
    duracion = Column(String(100), nullable=False)

    historial = relationship("HistorialMedico", back_populates="prescripciones")
    medicamento = relationship("Medicamento", back_populates="prescripciones")


class MensajeChat(Base):
    __tablename__ = "mensajes_chat"

    id = Column(Integer, primary_key=True, index=True)
    id_remitente = Column(Integer, ForeignKey("usuarios.id"), nullable=False)
    id_destinatario = Column(Integer, ForeignKey("usuarios.id"), nullable=False)
    contenido = Column(String(500), nullable=False)
    fecha_envio = Column(DateTime, nullable=False)

    remitente = relationship("Usuario", foreign_keys=[id_remitente])
    destinatario = relationship("Usuario", foreign_keys=[id_destinatario])


# Base.metadata.create_all(bind=engine)