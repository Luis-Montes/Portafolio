def retiro(saldo_actual):
    saldo_retirado = int(input("Cuanto deseas retirar: "))
    if saldo_retirado > saldo_actual:
        print("No tienes fondos suficientes!")
        return saldo_actual
    else:
        nuevo_saldo = saldo_actual - saldo_retirado
        print("Retiro exitoso")
        return nuevo_saldo

saldo = 1000

while True:

    print("Bienvenido al cajero automático")
    print("1- Consultar Saldo")
    print("2- Retirar efectivo")
    print("3- Salir")
    opcion = input("Selecciona una opcion: ")

    if opcion == "1":
        print(f"Tu saldo es de: {saldo}")

    if opcion == "2":
        saldo = retiro(saldo)

    if opcion == "3":
        print("Hasta luego!")
        break