import bcrypt

# 1. Simulamos el REGISTRO
password_plana = input("Crea una contraseña: ")
# Convertimos el texto a bytes y generamos el hash
password_hasheada = bcrypt.hashpw(password_plana.encode('utf-8'), bcrypt.gensalt())

print("Así se guardaría en tu JSON:", password_hasheada.decode('utf-8'))

# 2. Simulamos el LOGIN
intento = input("\nInicia sesión - Ingresa tu contraseña: ")

# Comparamos el intento contra el hash guardado
if bcrypt.checkpw(intento.encode('utf-8'), password_hasheada):
    print("¡Acceso concedido! Contraseña correcta.")
else:
    print("Acceso denegado.")
