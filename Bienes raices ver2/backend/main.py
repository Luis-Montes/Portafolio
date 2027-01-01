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
from pathlib import Path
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
    return usuario_desde_token(credenciales.credentials, db)


def usuario_desde_token(token: str, db: Session) -> Usuario:
    try:
        datos = jwt.decode(token, SECRET_KEY, algorithms=["HS256"])
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=401, detail="EL token expiro")
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=401, detail="Token invalido")

    email = datos.get("sub")
    if not email:
        raise HTTPException(status_code=401, detail="Token invalido")
    usuario = db.query(Usuario).filter(Usuario.email == email).first()
    if usuario is None:
        raise HTTPException(status_code=401, detail="Usuario no encontrado")
    return usuario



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

    return {"mensaje": "Nueva propiedad registrada", "id": propiedad.id}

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


@app.patch("/visitas/{visita_id}/estado")
async def actualizar_estado_visita(visita_id: int,
                                   estado: str,
                                   usuario: Usuario = Depends(usuario_actual),
                                   db: Session = Depends(get_db)):
    if usuario.rol == "vendedor":
        if estado not in {"confirmada", "rechazada"}:
            raise HTTPException(status_code=400, detail="El vendedor solo puede confirmar o rechazar citas")
        visita = db.query(citasVicita).join(Propiedad).filter(
            citasVicita.id == visita_id,
            Propiedad.vendedor_id == usuario.id
        ).first()
        estado_actual_requerido = "pendiente"
    elif usuario.rol == "cliente":
        if estado != "cancelada":
            raise HTTPException(status_code=400, detail="El cliente solo puede cancelar citas")
        visita = db.query(citasVicita).filter(
            citasVicita.id == visita_id,
            citasVicita.cliente_id == usuario.id
        ).first()
        estado_actual_requerido = "confirmada"
    else:
        raise HTTPException(status_code=403, detail="No tienes permiso para modificar citas")

    if visita is None:
        raise HTTPException(status_code=404, detail="Cita no encontrada")
    if visita.estado != estado_actual_requerido:
        raise HTTPException(
            status_code=409,
            detail=f"Solo se puede cambiar una cita en estado {estado_actual_requerido}"
        )

    mensaje_automatico = None
    visita.estado = estado
    if estado == "confirmada":
        mensaje_automatico = MensajeChat(
            id_remitente=usuario.id,
            id_destinatario=visita.cliente_id,
            contenido="¡Gracias por tu preferencia! Tu visita fue confirmada. ¿En qué puedo ayudarte?",
            fecha_envio=datetime.now(timezone.utc)
        )
        db.add(mensaje_automatico)
    db.commit()
    db.refresh(visita)
    if mensaje_automatico is not None:
        await manager.enviar_mensaje_privado({
            "tipo": "mensaje",
            "id": mensaje_automatico.id,
            "de": usuario.id,
            "id_remitente": usuario.id,
            "id_destinatario": visita.cliente_id,
            "contenido": mensaje_automatico.contenido,
            "fecha": str(mensaje_automatico.fecha_envio)
        }, visita.cliente_id)
    return {"mensaje": f"La cita fue {estado}", "estado": visita.estado}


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

    if not archivo.content_type or not archivo.content_type.startswith("image/"):
        raise HTTPException(status_code=400, detail="El archivo debe ser una imagen")

    extension = os.path.splitext(archivo.filename)[1]
    nombre_unico = f"{uuid.uuid4()}{extension}"
    ruta_guardado = f"imagenes/{nombre_unico}"

    with open(ruta_guardado, "wb") as buffer:
        shutil.copyfileobj(archivo.file, buffer)

    propiedad.imagen = f"/{ruta_guardado}"
    nueva_imagen = imagenesPropiedad(
        propiedad_id=propiedad_id, url_imagen=propiedad.imagen, descripcion=descripcion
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


def tiene_cita_confirmada(db: Session, id_cliente: int, id_vendedor: int) -> bool:
    return db.query(citasVicita.id).join(
        Propiedad, citasVicita.propiedad_id == Propiedad.id
    ).filter(
        citasVicita.cliente_id == id_cliente,
        Propiedad.vendedor_id == id_vendedor,
        citasVicita.estado == "confirmada"
    ).first() is not None


def puede_chatear(usuario: Usuario, id_otro_usuario: int, db: Session) -> bool:
    if usuario.rol == "cliente":
        return tiene_cita_confirmada(db, usuario.id, id_otro_usuario)
    if usuario.rol == "vendedor":
        return tiene_cita_confirmada(db, id_otro_usuario, usuario.id)
    return False


@app.get("/historial-chat/{id_otro_usuario}")
def historia_chat(id_otro_usuario: int, usuario: Usuario = Depends(usuario_actual), db: Session = Depends(get_db)):
    if not puede_chatear(usuario, id_otro_usuario, db):
        raise HTTPException(
            status_code=403,
            detail="El chat solo está disponible después de confirmar una cita con este vendedor"
        )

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


@app.get("/chat/conectados")
def usuarios_conectados(usuario: Usuario = Depends(usuario_actual), db: Session = Depends(get_db)):
    ids_conectados = manager.usuarios_conectados() - {usuario.id}
    if not ids_conectados:
        return {"usuarios": []}

    if usuario.rol == "cliente":
        filas = db.query(Propiedad.vendedor_id).join(
            citasVicita, citasVicita.propiedad_id == Propiedad.id
        ).filter(
            citasVicita.cliente_id == usuario.id,
            citasVicita.estado == "confirmada",
            Propiedad.vendedor_id.in_(ids_conectados)
        ).distinct().all()
        rol_contacto = "vendedor"
    elif usuario.rol == "vendedor":
        filas = db.query(citasVicita.cliente_id).join(
            Propiedad, citasVicita.propiedad_id == Propiedad.id
        ).filter(
            Propiedad.vendedor_id == usuario.id,
            citasVicita.estado == "confirmada",
            citasVicita.cliente_id.in_(ids_conectados)
        ).distinct().all()
        rol_contacto = "cliente"
    else:
        return {"usuarios": []}

    ids_contactos = {fila[0] for fila in filas}
    if not ids_contactos:
        return {"usuarios": []}
    usuarios = db.query(Usuario).filter(
        Usuario.id.in_(ids_contactos),
        Usuario.rol == rol_contacto
    ).order_by(Usuario.nombre.asc()).all()
    return {
        "usuarios": [
            {"id": conectado.id, "nombre": conectado.nombre, "rol": conectado.rol}
            for conectado in usuarios
        ]
    }


@app.websocket("/ws/{id_usuario}")
async def chat_en_vivo(websocket: WebSocket,
                       id_usuario: int,
                       token: str,
                       db: Session = Depends(get_db)):
    try:
        usuario = usuario_desde_token(token, db)
    except HTTPException:
        await websocket.close(code=1008, reason="Autenticación requerida")
        return

    if usuario.id != id_usuario:
        await websocket.close(code=1008, reason="Usuario no autorizado")
        return

    await manager.conectar(usuario.id, websocket)

    try:
        while True:
            datos = await websocket.receive_json()
            id_destinatario = datos.get("id_destinatario") if isinstance(datos, dict) else None
            contenido = datos.get("contenido") if isinstance(datos, dict) else None

            if (not isinstance(id_destinatario, int) or isinstance(id_destinatario, bool)
                    or id_destinatario == usuario.id):
                await websocket.send_json({"tipo": "error", "mensaje": "Destinatario no válido"})
                continue
            if not isinstance(contenido, str) or not contenido.strip() or len(contenido) > 500:
                await websocket.send_json({"tipo": "error", "mensaje": "El mensaje debe tener entre 1 y 500 caracteres"})
                continue
            if db.query(Usuario).filter(Usuario.id == id_destinatario).first() is None:
                await websocket.send_json({"tipo": "error", "mensaje": "El destinatario no existe"})
                continue
            if not puede_chatear(usuario, id_destinatario, db):
                await websocket.send_json({
                    "tipo": "error",
                    "mensaje": "Solo puedes chatear después de que el vendedor confirme una cita"
                })
                continue

            nuevo_mensaje = MensajeChat(
                id_remitente=usuario.id,
                id_destinatario=id_destinatario,
                contenido=contenido.strip(),
                fecha_envio = datetime.now(timezone.utc)
            )
            db.add(nuevo_mensaje)
            db.commit()

            paquete = {
                "id": nuevo_mensaje.id,
                "de": usuario.id,
                "id_remitente": usuario.id,
                "id_destinatario": id_destinatario,
                "contenido": nuevo_mensaje.contenido,
                "fecha": str(nuevo_mensaje.fecha_envio)
            }
            await websocket.send_json({"tipo": "enviado", **paquete})
            await manager.enviar_mensaje_privado({"tipo": "mensaje", **paquete}, id_destinatario)
    except WebSocketDisconnect:
        pass
    finally:
        manager.desconectar(usuario.id, websocket)


app.mount("/", StaticFiles(directory=Path(__file__).resolve().parent.parent / "frontend", html=True), name="frontend")