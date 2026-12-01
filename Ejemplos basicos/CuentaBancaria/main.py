from fastapi import FastAPI, HTTPException
from models import Cajero

app = FastAPI()

mi_cuenta = Cajero()

@app.get("/cuentas")
def obtener_cuentas():
    resultado = []
    for cuenta in mi_cuenta.cuenta:
        resultado.append(cuenta.a_diccionario())
    return resultado

@app.post("/cuentas/{cuenta}")
def cajero(cuenta: str):
    nueva_cuenta = mi_cuenta.crear_cuenta(cuenta)

    if nueva_cuenta is None:
        raise HTTPException(status_code=404, detail="Error al crear cuenta")
    return {"mensaje": "Cuenta creada con exito", "Bienvenido": nueva_cuenta}

@app.post("/cuentas/{cuenta}/ampliar_saldo")
def ampliar_saldo(cuenta: str, cantidad: float):
    cuenta_actualizada = mi_cuenta.ampliar_saldo(cuenta, cantidad=cantidad)
    if cuenta_actualizada is None:
        raise HTTPException(status_code=404, detail="Cuenta no encontrada")
    return {"mensaje": "Saldo ampliado con exito", "Cuenta actualizada": cuenta_actualizada}

