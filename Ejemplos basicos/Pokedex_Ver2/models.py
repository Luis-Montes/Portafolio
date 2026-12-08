import json, requests, bcrypt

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

class Entrenador:
    def __init__(self, username, password, pokemons = None):
        self.username = username
        self.password = password
        self.pokemons = pokemons if pokemons is not None else []

    def a_diccionario(self):
        lista_pokes = []
        for p in  self.pokemons:
            lista_pokes.append(p.a_diccionario())
        
        return {
            "username": self.username,
            "password": self.password,
            "pokemons": lista_pokes
        }

class SistemaPokedex:
    def __init__(self):
        self.entrenadores = self.cargar_datos()

    def cargar_datos(self):
        try:
            with open("entrenadores.json", "r", encoding="utf-8") as doc:
                datos_crudos = json.load(doc)
                lista_entrenadores = []

                for d in datos_crudos:
                    pokemons_del_entrenador = []
                    for p in d["pokemons"]:
                        poke_obj = Pokemon(p["name"], p["height"], p["weight"], p["types"])
                        pokemons_del_entrenador.append(poke_obj)

                    entrenador = Entrenador(d["username"], d["password"], pokemons_del_entrenador)
                    lista_entrenadores.append(entrenador)

                return lista_entrenadores
        except(FileNotFoundError, json.JSONDecodeError):
            with open("entrenadores.json", "w", encoding="utf-8") as doc:
                json.dump([], doc)
            return []

    def guardar_datos(self):
        lista_diccionarios = []
        for e in self-self.entrenadores:
            lista_diccionarios.append(e.a_diccionario())
        with open("entrenadores.json", "w", encoding="utf-8") as doc:
            json.dump(lista_diccionarios, doc, indent=4, ensure_ascii=False)

    def registro_entrenador(self, username: str, password: str):
        for e in self.entrenadores:
            if e.username == username:
                return None

        password_hash = bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")

        nuevo_entrenador = Entrenador(username, password_hash)
        self.entrenadores.append(nuevo_entrenador)
        self.guardar_datos()
        return nuevo_entrenador

    def login_entrenador(self, username: str, password: str):
        for e in self.entrenadores:
            if e.username == username:
                if bcrypt.checkpw(password.encode("utf-8"), e.password.encode("utf-8")):
                    return e
                else:
                    return None
        return None

    def atrapar_pokemon(self, entrenador: Entrenador, nombre_pokemon: str):
        url = f"https://pokeapi.co/api/v2/pokemon/{nombre_pokemon.lower()}"
        response = requests.get(url)

        if response.status_code == 200:
            data = response.json()
            name = data["name"]
            height = data["height"]
            weight = data["weight"]
            types = [t["type"]["name"] for t in data["types"]]

            nuevo_pokemon = Pokemon(name, height, weight, types)
            entrenador.pokemons.append(nuevo_pokemon)
            self.guardar_datos()
            return nuevo_pokemon
        else:
            return None