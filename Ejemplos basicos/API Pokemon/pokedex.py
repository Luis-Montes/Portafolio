import requests, json

# Inicio --- Clases ---

class Pokemon:
    def __init__(self, name, height, weight, types):
        self.name = name
        self.height = height
        self.weight = weight
        self.types = types

    def mostrar_info(self):
        print(f"Nombre: {self.name} - Altura: {self.height} - Peso: {self.weight}")
        for t in self.types:
            print("-", t["types"]["name"])

    def a_diccionario(self):
        return {
            "name": self.name,
            "height": self.height,
            "weight": self.weight,
            "types": self.types
        }
# Fin --- Clases ---


# Inicio --- Funciones ---

def pokedex_personal():
    try:
        with open("pokedex.json", "r", encoding="utf-8") as documento:
            return json.load(documento)
    except (FileNotFoundError, json.JSONDecodeError):
        with open("pokedex.json", "w") as documento:
            json.dump([], documento)
        return[]

def actualizar_pokedex(pokemons):
    with open("pokedex.json", "w", encoding="utf-8") as documento:
        json.dump(pokemons, documento, indent=4, ensure_ascii=False)

def ver_pokedex(pokemons):
    if len(pokemons) == 0:
        print("Aun no has registrado ningún pokémon en tu pokedex")
    else:
        for i, pokemon in enumerate(pokemons, start=1):
            print(f"{i}. Nombre: {pokemon['name']} - Altura: {pokemon['height']} - Peso: {pokemon['weight']}")
            for t in pokemon["types"]:
                print("-", t["type"]["name"])

def registrar_pokemon(pokemons):
    nombre_pokemon = input("Ingrese el nombre del Pokémon: ").lower()
    url = f"https://pokeapi.co/api/v2/pokemon/{nombre_pokemon}"

    respuesta = requests.get(url)
    if respuesta.status_code == 200:
        datos = respuesta.json()

        pokemon = {
            "name": datos["name"],
            "height": datos["height"],
            "weight": datos["weight"],
            "types":  datos["types"]
        }

        pokemons.append(pokemon)
        actualizar_pokedex(pokemons)
        print("Pokemon registrado!")
    else:
        print("Pokémon no encontrado")

def eliminar_pokemon(pokemons):
    if len(pokemons) == 0:
        print("Aún no tienes pokemons registrados.")
        return
    
    ver_pokedex(pokemons)

    pokemon_seleccionado = int(input("\nSelecciona al pokemon que deseas eliminar: ")) -1
    eleccion = input(f"¿Seguro que quieres eliminar a {pokemons[pokemon_seleccionado]['name']}? (Si/No): ")

    
    if eleccion == "Si":
        pokemons.pop(pokemon_seleccionado)
        actualizar_pokedex(pokemons)
        print("Pokemon eliminado de la pokedex.")
    elif eleccion == "No":
        return
    else:
        print("Selecciona una opcion valida")

def editar_pokemon(pokemons):
    if len(pokemons) == 0:
        print("Aún no tienes pokemons registrados.")
        return
    
    ver_pokedex(pokemons)

    pokemon_seleccionado = int(input("\nSelecciona al pokemon que deseas editar: ")) -1
    eleccion = input(f"¿Seguro que quieres editar a {pokemons[pokemon_seleccionado]['name']}? (Si/No): ")

    
    if eleccion == "Si":
        print("Recuerda que solo puedes cambiar el nombre del pokemon, si quieres cambiar la altura o el peso, elimina el registro y vuelve a registrarlo con los datos correctos.")
        nuevo_nombre = input("Ingrese el nuevo nombre del Pokémon: ").lower()
        url = f"https://pokeapi.co/api/v2/pokemon/{nuevo_nombre}"

        respuesta = requests.get(url)
        if respuesta.status_code == 200:
            datos = respuesta.json()

            pokemon = {
                "name": datos["name"],
                "height": datos["height"],
                "weight": datos["weight"],
                "types":  datos["types"]
            }

            pokemons[pokemon_seleccionado] = pokemon
            actualizar_pokedex(pokemons)
            print("Pokemon editado!")
        else:
            print("Pokémon no encontrado")
    elif eleccion == "No":
        return
    else:
        print("Selecciona una opcion valida")

# Fin --- Funciones ---

pokemones = pokedex_personal()

# Inicio --- Menú ---
while True:
    print("\n-- Bienvenido a la PokéDex --")

    print("\n-- MENÚ --")
    print("1- Ver lista de pokemons registrados")
    print("2- Agregar un nuevo registro de pokémon")
    print("3- Editar información de un pokémon del pokedex")
    print("4- Eliminar un pokémon del pokedex")
    print("5- Salir del pokedex")
    print("\n")
    opicion = input("Selecciona una opción: ")

    if opicion == "1":
        ver_pokedex(pokemones)

    elif opicion == "2":
        registrar_pokemon(pokemones)

    elif opicion == "3":
        editar_pokemon(pokemones)

    elif opicion == "4":
        eliminar_pokemon(pokemones)

    elif opicion == "5":
        print("Adios")
        break
    
    else:
        print("Selecciona una opción que este en el menú.")

# Fin --- Menú ---