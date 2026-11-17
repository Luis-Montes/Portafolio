import requests

nombre_pokemon = input("Ingrese el nombre del Pokémon: ").lower()
url = f"https://pokeapi.co/api/v2/pokemon/{nombre_pokemon}"

repuesta = requests.get(url)

if repuesta.status_code == 200:
    datos = repuesta.json()

    print("\n-- Datos Encontrados --")
    print("Nombre: ", datos["name"])
    print("Altura: ", datos["height"])
    print("Peso: ", datos["weight"])
    print("Tipo:")
    for t in datos["types"]:
        print("-", t["type"]["name"])

else:
    print("No se encontro el pokemon. revisa como lo escribiste")