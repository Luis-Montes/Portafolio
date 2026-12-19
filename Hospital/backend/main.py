from models import Doctor, Paciente, Secretaria, Usuario
from database import sessionmaker, get_db
from fastapi import FastAPI, HTTPException, Depends
from sqlalchemy.orm import Session
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
import jwt, bcrypt, requests, json
from datetime import datetime, timedelta, timezone

app = FastAPI()
SECRET_KEY = "esta_es_la_clave_maestra_que_nadie_conoce_jejeje"
seguridad = HTTPBearer()

@app.post("/registrar")
def registro(nombre: str, apellido: str, email: str, password: str, rol: str, telefono: str, edad: int = None, genero: str = None,
             direccion: str = None, especialidad: str = None, db: Session = Depends(get_db)):
    usuario = db.query(Usuario).filter(Usuario.email == email).first()

    if usuario:
        raise HTTPException(status_code=400, detail="Este correo ya esta registrado!")

    hashed = bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")

    if rol.lower() == "doctor":
        nuevo_doctor = Doctor(nombre=nombre, password_hash=hashed, apellido=apellido, email=email, especialidad=especialidad,
                               telefono=telefono)
        db.add(nuevo_doctor)
        db.commit()
        db.refresh(nuevo_doctor)

        return {"mensaje": f"El Doctor {nuevo_doctor.nombre} {nuevo_doctor.apellido} a sido registrado"}

    elif rol.lower() == "secretaria":
        nueva_secretaria = Secretaria(nombre=nombre, password_hash=hashed, apellido=apellido, email=email, telefono=telefono)

        db.add(nueva_secretaria)
        db.commit()
        db.refresh(nueva_secretaria)

        return {"mensaje": f"La secretaria {nueva_secretaria.nombre} {nueva_secretaria.apellido} a sido registrada"}

    elif rol.lower() == "paciente":
        nuevo_paciente = Paciente(nombre=nombre, password_hash=hashed, apellido=apellido, email=email, telefono=telefono, edad=edad, genero=genero, direccion=direccion)

        db.add(nuevo_paciente)
        db.commit()
        db.refresh(nuevo_paciente)

        return {"mensaje": f"El paciente {nuevo_paciente.nombre} {nuevo_paciente.apellido} a sido registrado"}

    else: raise HTTPException(status_code=400, detail="Rol no válido")
