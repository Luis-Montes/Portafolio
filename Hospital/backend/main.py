from models import Doctor, Paciente, Secretaria, Usuario, Cita, Medicamento, Prescripcion, HistorialMedico, MensajeChat
from chat_manager import ConnectionManager
from database import sessionmaker, get_db
from fastapi.middleware.cors import CORSMiddleware
from fastapi import FastAPI, HTTPException, Depends, WebSocket, WebSocketDisconnect
from sqlalchemy.orm import Session
from sqlalchemy import or_, and_
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
import jwt, bcrypt, requests, json
from datetime import datetime, timedelta, timezone
from pydantic import BaseModel
from typing import List
from fastapi.responses import RedirectResponse
from fastapi.staticfiles import StaticFiles

app = FastAPI()
SECRET_KEY = "esta_es_la_clave_maestra_que_nadie_conoce_jejeje"
seguridad = HTTPBearer()
manager = ConnectionManager()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"], # Permite conexiones desde cualquier origen en desarrollo
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

class ItemReceta(BaseModel):
    id_medicamento: int
    dosis: str
    duracion: str

class ConsultaCreate(BaseModel):
    diagnostico: str
    tratamiento: str
    prescripcion: List[ItemReceta]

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

@app.get("/")
def ir_al_login():
    return RedirectResponse(url="app/login.html")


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
        "id": usuario.id,
        "rol": usuario.rol,
        "exp": datetime.now(timezone.utc) + timedelta(minutes=30)
    }
    token = jwt.encode(datos, SECRET_KEY, algorithm="HS256")
    return {"access_token": token, "token_type": "bearer"}

@app.post("/citas")
def agendar_citas(id_doctor: int, fecha_hora: datetime, motivo: str, id_paciente: int = None, usuario: Usuario = Depends(usuario_actual), db: Session = Depends(get_db)):
    if usuario.rol == "doctor":
        raise HTTPException(status_code=403, detail="Los doctores no pueden agendar citas")
    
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

@app.post("/atender-cita/{id_cita}")
def atender_cita(datos: ConsultaCreate, id_cita: int, db: Session = Depends(get_db), usuario: Usuario = Depends(usuario_actual)):
    if usuario.rol != "doctor":
        raise HTTPException(status_code=403, detail="Solo el doctor puede atender citas medicas")
    
    cita = db.query(Cita).filter(Cita.id == id_cita, Cita.id_doctor == usuario.id, Cita.estado == "pendiente").first()

    if cita is None:
        raise HTTPException(status_code=404, detail="Cita no encontrada o no existe")

    nuevo_historial = HistorialMedico(
        id_paciente=cita.id_paciente,
        id_doctor=cita.id_doctor,
        fecha=datetime.now(timezone.utc),
        diagnostico=datos.diagnostico,
        tratamiento=datos.tratamiento
    )
    db.add(nuevo_historial)
    db.commit()
    db.refresh(nuevo_historial)

    for item in datos.prescripcion:
        nueva_prescripcion = Prescripcion(
            id_historial=nuevo_historial.id,
            id_medicamento=item.id_medicamento,
            dosis=item.dosis,
            duracion=item.duracion
        )
        db.add(nueva_prescripcion)
    cita.estado = "atendida"
    db.commit()
    return {"mensaje": "Cita atendida y receta generada con éxito", "id_historial": nuevo_historial.id}

@app.get("/mi-historial")
def mi_historial(usuario: Usuario = Depends(usuario_actual), db: Session = Depends(get_db)):
    if usuario.rol != "paciente":
        raise HTTPException(status_code=404, detail="Solo el paciente puede ver su historial medico")
    historial = db.query(HistorialMedico).filter(HistorialMedico.id_paciente == usuario.id).all()
    historial_medico = []
    for h in historial:

        recetas = []
        for p in h.prescripciones:
            recetas.append({
                "medicamento": p.medicamento.nombre,
                "dosis": p.dosis,
                "duracion": p.duracion
            })

        historial_medico.append(
            {
                "id": h.id,
                "id_doctor": f"{h.doctor.nombre} {h.doctor.apellido}",
                "fecha": h.fecha,
                "diagnostico": h.diagnostico,
                "tratamiento": h.tratamiento,
                "recetas": recetas
            }
        )
    return {
        "Paciente": f"{usuario.nombre} {usuario.apellido}",
        "Historia": historial_medico
    }


@app.get("/historial-chat/{id_otro_usuario}")
def historial_chat(id_otro_usuario: int, usuario: Usuario = Depends(usuario_actual), db: Session = Depends(get_db)):
    mensajes = db.query(MensajeChat).filter(
        or_(
            and_(MensajeChat.id_remitente == usuario.id, MensajeChat.id_destinatario == id_otro_usuario),
            and_(MensajeChat.id_remitente == id_otro_usuario, MensajeChat.id_destinatario == usuario.id)
        )
    ).order_by(MensajeChat.fecha_envio.asc()).all()

    historico_mensajes = []
    for m in mensajes:
        historico_mensajes.append(
            {
                "id": m.id,
                "de": m.remitente.nombre,
                "id_remitente": m.id_remitente,
                "contenido": m.contenido,
                "fecha": m.fecha_envio
            }
        )
    return {
        "mensajes": historico_mensajes
    }



@app.websocket("/ws/{id_usuario}")
async def chat_en_vivo(websocket: WebSocket, id_usuario: int, db: Session = Depends(get_db)):
    # aceptamos la coneccion y registramos al usuario
    await manager.conectar(id_usuario, websocket)

    try:
        while True:
            datos = await websocket.receive_json()

            nuevo_mensaje = MensajeChat(
                id_remitente = id_usuario,
                id_destinatario = datos["id_destinatario"],
                contenido = datos["contenido"],
                fecha_envio = datetime.now(timezone.utc)
            )
            db.add(nuevo_mensaje)
            db.commit()

            paquete = {
                "de": id_usuario,
                "contenido": datos["contenido"],
                "fecha": str(nuevo_mensaje.fecha_envio)
            }
            await manager.enviar_mensaje_privado(paquete, datos["id_destinatario"])
    except WebSocketDisconnect:
        manager.desconectar(id_usuario)


app.mount("/app", StaticFiles(directory="../frontend", html=True), name="frontend")
