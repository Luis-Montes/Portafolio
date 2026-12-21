from models import Entrenador, Pokemon
from database import sessionmaker, get_db
from fastapi import FastAPI, HTTPException, Depends
from sqlalchemy.orm import Session
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
import jwt, bcrypt, requests, json
from datetime import datetime, timedelta, timezone

app = FastAPI()
SECRET_KEY = "clave_secreta"
seguridad = HTTPBearer()

def obtener_entrenador_actual(credenciales: HTTPAuthorizationCredentials = Depends(seguridad), db: Session = Depends(get_db)):
    token = credenciales.credentials

    try:
        datos = jwt.decode(token, SECRET_KEY, algorithms=["HS256"])
        username = datos["sub"]
        entrenador = db.query(Entrenador).filter(Entrenador.username == username).first()

        if entrenador is None:
            raise HTTPException(status_code=401, detail="Entrenador no encontrado")
        return entrenador
    
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=401, detail="EL token expiro")
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=401, detail="Token invalido")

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


@app.post("/atrapar/{nombre_pokemon}")
def atrapar(nombre_pokemon: str, entrenador: Entrenador = Depends(obtener_entrenador_actual), db: Session = Depends(get_db)):
    poke = requests.get(f"https://pokeapi.co/api/v2/pokemon/{nombre_pokemon.lower()}")

    if poke.status_code == 200:
        data = poke.json()
        name = data["name"]
        height = data["height"]
        weight = data["weight"]
        types = ",".join([t["type"]["name"] for t in data["types"]])

        nuevo_poke = Pokemon(name=name, height=height, weight=weight, types=types, entrenador_id=entrenador.id)
        entrenador.pokemones.append(nuevo_poke)
        db.add(nuevo_poke)
        db.commit()
        db.refresh(nuevo_poke)
        return {
            "mensaje": f"¡{entrenador.username} atrapó a {nuevo_poke.name}!",
            "pokemon": {"id": nuevo_poke.id, "name": nuevo_poke.name, "types": nuevo_poke.types}
        }
    else:
        raise HTTPException(status_code=404, detail="Pokémon no encontrado")

@app.get("/mis-pokemones")
def ver_pokemones(entrenador: Entrenador = Depends(obtener_entrenador_actual)):
    lista_pokes = [
        {"id": p.id, "name": p.name, "height": p.height, "weight": p.weight, "types": p.types}
        for p in entrenador.pokemones
    ]
    return {
        "entrenador": entrenador.username,
        "pokemones": lista_pokes
    }


@app.delete("/liberar/{pokemon_id}")
def liberar_pokemon(pokemon_id: int, entrenador: Entrenador = Depends(obtener_entrenador_actual), db: Session = Depends(get_db)):
    pokemon = db.query(Pokemon).filter(Pokemon.id == pokemon_id, Pokemon.entrenador_id == entrenador.id).first()

    if pokemon is None:
        raise HTTPException(status_code=404, detail="Pokémon no encontrado o no pertenece al entrenador")

    db.delete(pokemon)
    db.commit()
    return {"mensaje": f"¡{entrenador.username} liberó a {pokemon.name}!"}


@app.put("/actualizar-entrenador")
def actualizar_entrenador(username: str = None, password: str = None, entrenador: Entrenador = Depends(obtener_entrenador_actual), db: Session = Depends(get_db)):
    if username:
        usuario_ocupado = db.query(Entrenador).filter(Entrenador.username == username).first()
        if usuario_ocupado and usuario_ocupado.id != entrenador.id:
            raise HTTPException(status_code=400, detail="El nombre de usuario ya está en uso")
        entrenador.username = username
    if password:
        hashed = bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")
        entrenador.password_hash = hashed

    db.commit()
    db.refresh(entrenador)
    return {"mensaje": f"Entrenador {entrenador.username} actualizado con éxito"}