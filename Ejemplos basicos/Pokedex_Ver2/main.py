# Primero tenemos que importar las bibliotecas de fastApi y traer el documento con las clases que vamos a necesitas
from fastapi import FastAPI, HTTPException, Depends
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from models import SistemaPokedex, Entrenador
import jwt
from datetime import datetime, timedelta, timezone



# Aqui necesitasmo iniciar la aplicacion de fastApi y crear un objeto de la clase FastAPI
app = FastAPI()
seguridad = HTTPBearer()
sistema_pokedex = SistemaPokedex()

SECRET_KEY = "clave_secreta"

def obtener_entrenador_actual(credenciales: HTTPAuthorizationCredentials = Depends(seguridad)):
    token = credenciales.credentials

    try:
        datos = jwt.decode(token, SECRET_KEY, algorithms=["HS256"])
        username = datos["sub"]

        for e in sistema_pokedex.entrenadores:
            if e.username == username:
                return e
        raise HTTPException(status_code=401, detail="Entrenador no encontrado")

    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=401, detail="El token expiro")
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=401, detail="Token invalido")

# Creamos las rutas para registrar entrenadores - iniciar sesion - y atrapar pokemon
@app.post("/registrar")
def registrar_entrenador(username: str, password: str):
    nuevo_entrenador = sistema_pokedex.registro_entrenador(username, password)

    if nuevo_entrenador is None:
        raise HTTPException(status_code=400, detail="ocurrio un error en el registro")
    else:
        return {"mensaje": "Entrenador registrado con exito"}

@app.post("/login")
def login(username: str, password: str):
    entrenador = sistema_pokedex.login_entrenador(username, password)

    if entrenador is None:
        raise HTTPException(status_code=401, detail="Error de acceso")
    else:
        datos_pase = {
            "sub": entrenador.username,
            "exp": datetime.now(timezone.utc) + timedelta(minutes=30)
        }

        token = jwt.encode(datos_pase, SECRET_KEY, algorithm="HS256")

        return {"access_token": token, "token_type": "bearer"}

@app.get("/mis-pokemones")
def ver_mis_pokemones(entrenador: Entrenador = Depends(obtener_entrenador_actual)):
    resultados = []
    for p in entrenador.pokemons:
        resultados.append(p.a_diccionario())
    return {"entrenador": entrenador.username, "pokemones": resultados}

@app.post("/atrapar/{nombre_pokemon}")
def atrapar(nombre_pokemon: str, entrenador: Entrenador = Depends(obtener_entrenador_actual)):
    nuevo_poke = sistema_pokedex.atrapar_pokemon(entrenador, nombre_pokemon)

    if nuevo_poke is None:
        raise HTTPException(status_code=404, detail="Pokemon no encontrado")
    return {"mensaje": f"!{entrenador.username} atrapo a {nuevo_poke.name}", "pokemons": nuevo_poke.a_diccionario()}