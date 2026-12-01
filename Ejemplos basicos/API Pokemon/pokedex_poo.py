import json, requests

class Pokemon:
    def __init__(self, name, height, weight, types):
        self.name = name
        self.height = height
        self.weight = weight
        self.types = types

    def mostrar_info(self):
        print(f"Nombre: {self.name} - Altura: {self.height} - Peso: {self.weight}")
        for t in self.types:
            print("-", t["type"]["name"])

    def a_diccionario(self):
        return {
            "name": self.name,
            "height": self.height,
            "weight": self.weight,
            "types": self.types
        }

class pokedex:
    def __init__(self):
        self.pokemones = self.cargar_datos()

    def cargar_datos(self):
        try:
            with open("pokedex.json", "r", encoding="utf_8") as doc:
                datos_crudos = json.load(doc)
                lista_objetos = []
                for d in datos_crudos:
                    poke = Pokemon(d["name"], d["height"], d["weight"], d["types"])
                    lista_objetos.append(poke)
                return lista_objetos
        except (FileNotFoundError, json.JSONDecodeError):
            with open("pokedex.json", "w", encoding="utf-8") as doc:
                json.dump([], doc)
            return []

    def guardar_datos(self):
        lista_diccionarios = []
        for p in self.pokemones:
            lista_diccionarios.append(p.a_diccionario())

        with open("pokedex.json", "w", encoding="utf-8") as doc:
            json.dump(lista_diccionarios, doc, indent=4, ensure_ascii=False)

    def ver_todos(self):
        if len(self.pokemones) == 0:
            print("Aún no has registrado ningun pokémon.")
        else:
            for i, poke in enumerate(self.pokemones, start=1):
                print(f"\n--- {i} ---")
                poke.mostrar_info()


    def agregar_pokemon(self):
        nombre_pokemon = input("Ingrese el nombre del Pokémon: ").lower()
        url = f"https://pokeapi.co/api/v2/pokemon/{nombre_pokemon}"

        respuesta = requests.get(url)
        if respuesta.status_code == 200:
            datos = respuesta.json()

            pokemon = Pokemon(datos["name"], datos["height"], datos["weight"], datos["types"])
            self.pokemones.append(pokemon)
            self.guardar_datos()
            print(f"Pokémon {pokemon.name} agregado a la pokedex.")
        else:
            print("No se encontró el Pokémon. Por favor, verifica el nombre e intenta nuevamente.")

    def editar_pokemon(self):
        if len(self.pokemones) == 0:
            print("Aún no has registrado ningun pokémon.")
            return

        self.ver_todos()
        indice = int(input("Ingrese el número del Pokémon que desea editar: ")) - 1

        if 0 <= indice < len(self.pokemones):
            pokemon = self.pokemones[indice]
            print(f"Editando información de {pokemon.name}:")
            nuevo_nombre = input(f"Nuevo nombre (actual: {pokemon.name}): ") or pokemon.name
            nueva_altura = input(f"Nueva altura (actual: {pokemon.height}): ") or pokemon.height
            nuevo_peso = input(f"Nuevo peso (actual: {pokemon.weight}): ") or pokemon.weight

            pokemon.name = nuevo_nombre
            pokemon.height = nueva_altura
            pokemon.weight = nuevo_peso

            self.guardar_datos()
            print(f"Información de {pokemon.name} actualizada.")
        else:
            print("Número de Pokémon inválido.")

    def eliminar_pokemon(self):
        if len(self.pokemones) == 0:
            print("Aún no has registrado ningun pokémon.")
            return

        self.ver_todos()
        indice = int(input("Ingrese el número del Pokémon que desea eliminar: ")) - 1

        if 0 <= indice < len(self.pokemones):
            pokemon = self.pokemones[indice]
            confirmacion = input(f"¿Está seguro de que desea eliminar a {pokemon.name}? (Si/No): ").lower()
            if confirmacion == "si":
                self.pokemones.pop(indice)
                self.guardar_datos()
                print(f"{pokemon.name} ha sido eliminado de la pokedex.")
            else:
                print("Eliminación cancelada.")
        else:
            print("Número de Pokémon inválido.")

mi_pokedex = pokedex()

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
        mi_pokedex.ver_todos()

    elif opicion == "2":
        mi_pokedex.agregar_pokemon()

    elif opicion == "3":
        mi_pokedex.editar_pokemon()

    elif opicion == "4":
        mi_pokedex.eliminar_pokemon()
    elif opicion == "5":
        print("Adios")
        break
    
    else:
        print("Selecciona una opción que este en el menú.")

# Fin --- Menú ---