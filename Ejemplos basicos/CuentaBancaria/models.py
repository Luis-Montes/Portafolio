import json, requests

class CuentaBancaria:
    def __init__(self, titular, saldo=0,):
        self.titular = titular
        self.saldo = saldo

    def a_diccionario(self):
        return {
            "titular": self.titular,
            "saldo": self.saldo
        }

class Cajero:
    def __init__(self):
        self.cuenta = self.cargar_cuentas()

    def cargar_cuentas(self):
        try:
            with open("cuentas.json", "r", encoding="utf-8") as doc:
                datos_crudos = json.load(doc)
                lista_objetos = []
                for d in datos_crudos:
                    cuenta = CuentaBancaria(d["titular"], d["saldo"])
                    lista_objetos.append(cuenta)
                return lista_objetos
        except (FileNotFoundError, json.JSONDecodeError):
            with open("cuentas.json", "w", encoding="utf-8") as doc:
                json.dump([], doc)
            return []

    def guardar_datos(self):
        lista_diccionarios = []
        for p in self.cuenta:
            lista_diccionarios.append(p.a_diccionario())

        with open("cuentas.json", "w", encoding="utf-8") as doc:
            json.dump(lista_diccionarios, doc, indent=4, ensure_ascii=False)


    def crear_cuenta(self, nombre_titular: str, saldo: float = 0):

        nueva_cuenta = CuentaBancaria(nombre_titular, saldo)

        self.cuenta.append(nueva_cuenta)

        self.guardar_datos()
        return nueva_cuenta.a_diccionario()

    def ampliar_saldo(self, nombre_titular: str, cantidad: float):
        for cuenta in self.cuenta:
            if cuenta.titular == nombre_titular:
                cuenta.saldo += cantidad
                self.guardar_datos()
                return cuenta.a_diccionario()