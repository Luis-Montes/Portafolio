import jwt
from datetime import datetime, timedelta, timezone

SECRET_KEY = "clave_secreta_del_banco"

# 1. CREAMOS EL TOKEN (Simulando que el Login fue exitoso)
datos_del_pase = {
    "sub": "Luis", # 'sub' (subject) es el estándar para guardar el usuario
    "exp": datetime.now(timezone.utc) + timedelta(minutes=30) # Caduca en 30 min
}

token = jwt.encode(datos_del_pase, SECRET_KEY, algorithm="HS256")
print("Tu Pase VIP (Token JWT):\n", token)

# 2. VERIFICAMOS EL TOKEN (Simulando que entras a una ruta privada)
try:
    datos_leidos = jwt.decode(token, SECRET_KEY, algorithms=["HS256"])
    print("\nToken válido. Bienvenido de nuevo:", datos_leidos["sub"])
except jwt.ExpiredSignatureError:
    print("\nEl token ya caducó, inicia sesión de nuevo.")
except jwt.InvalidTokenError:
    print("\nToken falso o alterado.")
