#Importar todo lo necesario
from models import Usuario, citasVicita, Propiedad, MensajeChat, imagenesPropiedad, Vendedor, Cliente, Favoritos
from chat_manager import ConnectionManager
from fastapi import FastAPI, HTTPException, Depends, UploadFile, File, WebSocket, WebSocketDisconnect
from sqlalchemy.orm import Session
from database import get_db
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
import jwt, bcrypt
from datetime import datetime, timezone, timedelta
from fastapi.responses import RedirectResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy import or_, and_
import os
import shutil
import uuid
#Crear la variable de FastApi
app = FastAPI()
SECRET_KEY = "esta_es_la_clave_maestra_que_nadie_conoce_jejeje"
seguridad = HTTPBearer()
manager = ConnectionManager()
os.makedirs("imagenes", exist_ok=True)

app.mount("/imagenes", StaticFiles(directory="imagenes"), name="imagenes")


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

@app.post("/registro")
def registro(nombre: str, apellido: str, email: str, 
             password: str, rol: str, telefono: str = None, 
             direccion: str = None, db: Session = Depends(get_db)):

    usuario = db.query(Usuario).filter(Usuario.email == email).first()

    if usuario:
        raise HTTPException(status_code=400, detail="Ya existe un usuario con este correo.")

    hash_pass = bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")
    
    if rol.lower() == "vendedor":
        nuevo_vendedor = Vendedor(nombre=nombre, apellido=apellido, password_hash=hash_pass, email=email, telefono=telefono)
        db.add(nuevo_vendedor)
        db.commit()
        db.refresh(nuevo_vendedor)

        return {"mensaje": f"El nuevo vendedor {nuevo_vendedor.nombre} {nuevo_vendedor.apellido} fue registrado con exito"}
    
    elif rol.lower() == "cliente":
        nuevo_cliente = Cliente(nombre=nombre, apellido=apellido, email=email, password_hash=hash_pass, telefono=telefono, direccion=direccion)
        db.add(nuevo_cliente)
        db.commit()
        db.refresh(nuevo_cliente)

        return {"mensaje": f"El cliente {nuevo_cliente.nombre} {nuevo_cliente.apellido} fue registrado con exito"}

    else: raise HTTPException(status_code=400, detail="Rol no válido")

@app.post("/registro_propiedades")
def registro_propiedades(titulo: str, 
                         precio: float, 
                         habitaciones: int,
                         banos: int, 
                         estacionamientos: int,
                         imagen: str = None, 
                         descripcion: str = None, 
                         usuario: Usuario = Depends(usuario_actual),
                         db: Session = Depends(get_db)):
    
    if usuario.rol != "vendedor":
        raise HTTPException(status_code=403 ,detail="El cliente no puede registrar propiedades solo los vendedores")


    propiedad = Propiedad(vendedor_id=usuario.id, 
                          titulo=titulo, 
                          precio=precio, 
                          wc=banos, 
                          habitaciones=habitaciones, 
                          estacionamientos=estacionamientos, 
                          descripcion=descripcion, 
                          imagen=imagen)
    db.add(propiedad)
    db.commit()
    db.refresh(propiedad)

    return {"mensaje": f"Nueva propiedad registrada"}

@app.get("/propiedades")
def propiedades(db: Session = Depends(get_db)):
    propiedades = db.query(Propiedad).all()

    lista_propiedades = []
    for propiedad in propiedades:
        lista_propiedades.append(
            {
                "id": propiedad.id,
                "titulo": propiedad.titulo,
                "precio": propiedad.precio,
                "imagen": propiedad.imagen,
                "descripcion": propiedad.descripcion,
                "habitaciones": propiedad.habitaciones,
                "wc": propiedad.wc,
                "estacionamientos": propiedad.estacionamientos,
                "vendedor": f"{propiedad.vendedor.nombre} {propiedad.vendedor.apellido}"
            }
        )

    return {"propiedades": lista_propiedades}

@app.post("/mis-propiedades/{propiedad_id}")
def mis_propiedades(propiedad_id: int, usuario: Usuario = Depends(usuario_actual), db: Session = Depends(get_db)):
    if usuario.rol != "cliente":
        raise HTTPException(status_code=403, detail="Solo los clientes pueden guardar en favoritos")

    propiedad = db.query(Propiedad).filter(Propiedad.id == propiedad_id).first()
    if propiedad is None:
        raise HTTPException(status_code=404, detail="La propiedad no existe")

    ya_se_guardo = db.query(Favoritos).filter(Favoritos.cliente_id == usuario.id, Favoritos.propiedad_id == propiedad_id).first()
    if ya_se_guardo:
        raise HTTPException(status_code=400, detail="Esta propiedad ya se encuentra en tus favoritos")

    favorito = Favoritos(propiedad_id=propiedad_id, cliente_id=usuario.id)
    db.add(favorito)
    db.commit()
    db.refresh(favorito)
    return {"mensaje": f"Propiedad {favorito.propiedad.titulo} se agrego a la lista de {favorito.cliente.nombre} {favorito.cliente.apellido}"}


@app.post("/visitas/{propiedad_id}")
def agendar_visita(propiedad_id: int,
                   fecha_hora: datetime, 
                   notas: str = None, 
                   db: Session = Depends(get_db), 
                   usuario: Usuario = Depends(usuario_actual)):
    if usuario.rol != "cliente":
        raise HTTPException(status_code=403, detail="Solo los clientes pueden agendar citas")
    propiedad = db.query(Propiedad).filter(Propiedad.id == propiedad_id).first()
    if propiedad is None:
        raise HTTPException(status_code=404, detail="Propiedad no encontrada!")

    cita = citasVicita(propiedad_id=propiedad_id, cliente_id=usuario.id, fecha_hora=fecha_hora, notas=notas)
    db.add(cita)
    db.commit()
    db.refresh(cita)

    return {"mensaje": f"La cita con fecha {cita.fecha_hora} fue agendada!"}


@app.get("/mis-citas")
def mis_citas(usuario: Usuario = Depends(usuario_actual), db: Session = Depends(get_db)):
    if usuario.rol == "cliente":
        visitas = db.query(citasVicita).filter(citasVicita.cliente_id == usuario.id).all()
    elif usuario.rol == "vendedor":
        visitas = db.query(citasVicita).join(Propiedad).filter(Propiedad.vendedor_id == usuario.id).all()
    else:
        raise HTTPException(status_code=404, detail="No se encontro ningun usuario")

    citas = []

    for visita in visitas:
        citas.append({
            "id_visita": visita.id,
            "cliente": f"{visita.cliente.nombre}",
            "titulo": visita.propiedad.titulo,
            "propiedad": visita.propiedad.imagen,
            "fecha": visita.fecha_hora,
            "estado": visita.estado,
            "notas": visita.notas
        })

    return {"citas": citas}


@app.post("/propiedades/{propiedad_id}/imagen")
def subir_imagen_propiedad(propiedad_id: int, 
                           descripcion: str = None, 
                           archivo: UploadFile = File(...), 
                           usuario: Usuario = Depends(usuario_actual), 
                           db: Session = Depends(get_db)):
    if usuario.rol != "vendedor":
        raise HTTPException(status_code=403, detail="solo los vendedores puede cargar imagenes")

    propiedad = db.query(Propiedad).filter(Propiedad.id == propiedad_id, Propiedad.vendedor_id == usuario.id).first()

    if propiedad is None:
        raise HTTPException(status_code=404, detail="Propiedad no encontrada")

    extension = os.path.splitext(archivo.filename)[1]
    nombre_unico = f"{uuid.uuid4()}{extension}"
    ruta_guardado = f"imagenes/{nombre_unico}"

    with open(ruta_guardado, "wb") as buffer:
        shutil.copyfileobj(archivo.file, buffer)

    nueva_imagen = imagenesPropiedad(
        propiedad_id=propiedad_id, url_imagen=f"/{ruta_guardado}", descripcion=descripcion
    )
    db.add(nueva_imagen)
    db.commit()
    db.refresh(nueva_imagen)

    return {"mensaje": "Imagen subida con éxito", "url": nueva_imagen.url_imagen}


@app.get("/mis-favoritos")
def mis_favoritos(usuario: Usuario = Depends(usuario_actual), db: Session = Depends(get_db)):
    if usuario.rol != "cliente":
        raise HTTPException(status_code=403, detail="Favoritos solo esta disponible para los clientes")

    favoritos = db.query(Favoritos).filter(Favoritos.cliente_id == usuario.id).all()

    mis_favoritos_guardadas = []
    for f in favoritos:
        mis_favoritos_guardadas.append(
            {
                "id_favorito": f.id,
                "propiedad_id": f.propiedad.id,
                "titulo": f.propiedad.titulo,
                "precio": f.propiedad.precio,
                "imagen": f.propiedad.imagen,
                "fecha_guardado": f.fecha_guardado
            }
        )
    return {
        "favoritos": mis_favoritos_guardadas
    }


@app.get("/historial-chat/{id_otro_usuario}")
def historia_chat(id_otro_usuario: int, usuario: Usuario = Depends(usuario_actual), db: Session = Depends(get_db)):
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


# app.mount("/app", StaticFiles(directory="../frontend", html=True), name="frontend")