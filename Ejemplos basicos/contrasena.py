usuario = input("ingresa tu usuario: ")
contrasena = input("Ingresa contraseña: ")

if len(contrasena) < 8:
    print("La contraseña debe tener mas de 8 caracteres")
elif usuario == contrasena:
    print("La contraseña no debe ser igual al usuario")
elif any(c.isspace() for c in contrasena):
    print("La contrasena no debe tener espacios")
else:
    print("Contraseña guardada exitosamente")
