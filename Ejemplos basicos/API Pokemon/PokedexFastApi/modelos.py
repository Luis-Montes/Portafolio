import json, requests

class Pokemon:
    def __init__(self, name, height, weight, types):
        self.name = name
        self.height = height
        self.weight = weight
        self.types = types


    def a_diccionario(self):
        return {
            "name": self.name,
            "height": self.height,
            "weight": self.weight,
            "types": self.types
        }



class Pokedex:
    def __init__(self):
        self.pokemones = self.cargar_datos()

    def cargar_datos(self):
        try:
            with open("pokedex.json", "r", encoding="utf-8") as doc:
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


    def agregar_pokemon(self, nombre_pokemon):
        url = f"https://pokeapi.co/api/v2/pokemon/{nombre_pokemon.lower()}"
        respuesta = requests.get(url)

        if respuesta.status_code == 200:
            datos = respuesta.json()
            pokemon = Pokemon(datos["name"], datos["height"], datos["weight"], datos["types"])
            self.pokemones.append(pokemon)
            self.guardar_datos()

            return pokemon.a_diccionario()
        else:
            return None

