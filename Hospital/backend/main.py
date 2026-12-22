from models import Doctor, Paciente, Secretaria, Usuario, Cita, Medicamento, Prescripcion, HistorialMedico
from database import sessionmaker, get_db
from fastapi import FastAPI, HTTPException, Depends
from sqlalchemy.orm import Session
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
import jwt, bcrypt, requests, json
from datetime import datetime, timedelta, timezone

app = FastAPI()
SECRET_KEY = "esta_es_la_clave_maestra_que_nadie_conoce_jejeje"
seguridad = HTTPBearer()

def usuario_actual(credenciales: HTTPAuthorizationCredentials = Depends(seguridad), db: Session = Depends(get_db)):
    token = credenciales.credentials
    try:
        datos = jwt.decode(token, SECRET_KEY, algorithms=["HS256"])
        email = datos["sub"]
        usuario = db.query(Usuario).filter(Usuario.email == email).first()

        if usuario is None:
            raise HTTPException(status_code=401, detail="Usuario no encontrado")
        return usuario
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=401, detail="EL token expiro")
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=401, detail="Token invalido")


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


@app.post("/login")
def login(email: str, password: str, db: Session = Depends(get_db)):
    usuario = db.query(Usuario).filter(Usuario.email == email).first()
    if usuario is None or not bcrypt.checkpw(password.encode("utf-8"), usuario.password_hash.encode("utf-8")):
        raise HTTPException(status_code=401, detail="Credenciales incorrectas")
    datos = {
        "sub": usuario.email,
        "rol": usuario.rol,
        "exp": datetime.now(timezone.utc) + timedelta(minutes=30)
    }
    token = jwt.encode(datos, SECRET_KEY, algorithm="HS256")
    return {"access_token": token, "token_type": "bearer"}

@app.post("/citas")
def agendar_citas(id_doctor: int, fecha_hora: datetime, motivo: str, id_paciente: int = None, usuario: Usuario = Depends(usuario_actual), db: Session = Depends(get_db)):
    if usuario.rol == "doctor":
        raise HTTPException(status_code=403, detail="Solo los doctores pueden agendar citas")
    
    elif usuario.rol == "paciente":
        paciente_final = usuario.id

    elif usuario.rol == "secretaria":
        if id_paciente is None:
            raise HTTPException(status_code=400, detail="La secretaria debe indicar el ID del paciente")
        paciente_final = id_paciente

    else: raise HTTPException(status_code=403, detail="Rol no autorizado")

    doctor_db = db.query(Usuario).filter(Usuario.id == id_doctor, Usuario.rol == "doctor").first()
    paciente_db = db.query(Usuario).filter(Usuario.id == paciente_final, Usuario.rol == "paciente").first()
    
    if doctor_db is None or paciente_db is None:
        raise HTTPException(status_code=404, detail="Doctor o pacinete no encontrado")
    cita = Cita(id_doctor=id_doctor, id_paciente=paciente_final, fecha_hora=fecha_hora, motivo=motivo)
    db.add(cita)
    db.commit()
    db.refresh(cita)
    return {"mensaje": f"La cita fue registrada!"}

@app.get("/mis-citas")
def ver_citas(usuario: Usuario = Depends(usuario_actual), db: Session = Depends(get_db)):
    if usuario.rol == "doctor":
        citas = db.query(Cita).filter(Cita.id_doctor == usuario.id).all()
    elif usuario.rol == "paciente":
        citas = db.query(Cita).filter(Cita.id_paciente == usuario.id).all()
    elif usuario.rol == "secretaria":
        citas = db.query(Cita).all()
    else: raise HTTPException(status_code=403, detail="Rol no autorizado")

    resultado = []
    for c in citas:
        resultado.append({
            "id_cita": c.id,
            "paciente": f"{c.paciente.nombre} {c.paciente.apellido}",
            "doctor": f"{c.doctor.nombre} {c.doctor.apellido}",
            "fecha_hora": c.fecha_hora,
            "motivo": c.motivo,
            "estado": c.estado
        })

    # ESTA FORMA ES LIST COMPREHESION
    # resultado = [
    #     {
    #         "id_cita": c.id,
    #         "paciente": f"{c.paciente.nombre} {c.paciente.apellido}",
    #         "doctor": f"{c.doctor.nombre} {c.doctor.apellido}",
    #         "fecha_hora": c.fecha_hora,
    #         "motivo": c.motivo,
    #         "estado": c.estado
    #     }
    #     for c in citas
    # ]
    return {"citas": resultado}

@app.post("/medicamentos")
def registrar_medicamento(nombre: str, descripcion: str, db: Session = Depends(get_db), usuario: Usuario = Depends(usuario_actual)):
    if usuario.rol == "paciente":
        raise HTTPException(status_code=403, detail="El paciente no es capas de registrar medicamentos")
    else:
        nuevo_medicamento = Medicamento(nombre=nombre, descripcion=descripcion)
        db.add(nuevo_medicamento)
        db.commit()
        db.refresh(nuevo_medicamento)
        return {"mensaje": f"El medicamento {nuevo_medicamento.nombre} fue registrado exitosamente!"}


@app.get("/medicamentos")
def ver_medicamentos(db: Session = Depends(get_db), usuario: Usuario = Depends(usuario_actual)):
    if usuario.rol == "paciente":
        raise HTTPException(status_code=403, detail="El paciente no es capas de ver medicamentos")

    medicamentos = db.query(Medicamento).all()
    
    resultados = []
    for m in medicamentos:
        resultados.append(
            {
                "id": m.id,
                "nombre": m.nombre,
                "descripcion": m.descripcion
            }
        )
    return {"medicamentos": resultados}