from models import Entrenador
from database import sessionmaker, get_db
from fastapi import FastAPI, HTTPException, Depends
from sqlalchemy.orm import Session
import jwt, bcrypt
from datetime import datetime, timedelta, timezone

app = FastAPI()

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