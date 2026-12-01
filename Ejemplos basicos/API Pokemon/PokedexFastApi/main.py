from fastapi import FastAPI, HTTPException
from modelos import Pokedex

app = FastAPI()

mi_Pokedex = Pokedex()

@app.get("/pokedex")
def obtener_pokemones():
    resultado = []
    for poke in mi_Pokedex.pokemones:
        resultado.append(poke.a_diccionario())
    return resultado


@app.post("/pokedex/{nombre_pokemon}")
def atrapar_pokemon(nombre_pokemon: str):
    nuevo_poke = mi_Pokedex.agregar_pokemon(nombre_pokemon)

    if nuevo_poke is None:
        raise HTTPException(status_code=404, detail="Pokemon no encontrado")

    return {"mensaje": "Pokémon atrapado con exito", "pokemon": nuevo_poke}

