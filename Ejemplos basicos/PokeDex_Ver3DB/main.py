from models import Entrenador
from database import sessionmaker, get_db
from fastapi import FastAPI, HTTPException, Depends
from sqlalchemy.orm import Session
import jwt, bcrypt
from datetime import datetime, timedelta, timezone

app = FastAPI()
SECRET_KEY = "clave_secreta"

@app.post("/registrar")
def registrar_entrenador(username: str, password: str, db: Session = Depends(get_db)):
    entrenador = db.query(Entrenador).filter(Entrenador.username == username).first()

    if entrenador:
        raise HTTPException(status_code=400, detail="Ocurrio un error en el registro")
    
    hashed = bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")


    entrenador_nuevo = Entrenador(username=username, password_hash=hashed)
    db.add(entrenador_nuevo)
    db.commit()
    db.refresh(entrenador_nuevo)

    return {"mensaje": f"Entrenador {entrenador_nuevo.username} registrado con éxito"}

@app.post("/login")
def login(username: str, password: str, db: Session = Depends(get_db)):
    entrenador = db.query(Entrenador).filter(Entrenador.username == username).first()
    if entrenador is None or not bcrypt.checkpw(password.encode("utf-8"), entrenador.password_hash.encode("utf-8")):
        raise HTTPException(status_code=401, detail="Credenciales incorrectas")
    datos = {
        "sub": entrenador.username,
        "exp": datetime.now(timezone.utc) + timedelta(minutes=30)
    }
    token = jwt.encode(datos, SECRET_KEY, algorithm="HS256")
    return {"access_token": token, "token_type": "bearer"}