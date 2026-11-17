def leer_tareas():
    with open("tareas.txt", "r") as documento:
        lista_tareas = documento.readlines()

    return lista_tareas


def crear_tarea(lista):
    tarea = input("Ingresa la nueva tarea: ")
    lista.append(tarea + "\n")

    with open("tareas.txt", "w") as archivo:
        archivo.writelines(lista)
    print("Tarea guardada!")

def completar_tarea(lista):
    if len(lista) == 0:
        print("No hay tareas aún.")
    else:
        for i, t in enumerate(lista):
            print(f"{i}. {t.strip()}")

    tarea = int(input("Selecciona el numero de la tarea a eliminar: "))

    if tarea >= 0 and tarea < len(lista):
        lista.pop(tarea)
        with open("tareas.txt", "w") as archivo:
            archivo.writelines(lista)
        print("Tarea completada con exito")
    else:
        print("Número de tarea no encontrado.")



mis_tareas = leer_tareas()

while True:
    print("**BIENVENIDO AL MENÚ**")
    print("1- Ver lista de tareas")
    print("2- Crear nueva tarea")
    print("3- Completar tarea")
    print("4- Salir")

    opcion = input("Selecciona una opción: ")

    if opcion == "1":
        if len(mis_tareas) == 0:
            print("No hay tareas aún.")
        else:
            for i, t in enumerate(mis_tareas):
                print(f"{i}. {t.strip()}")

    elif opcion == "2":
        crear_tarea(mis_tareas)

    elif opcion == "3":
        completar_tarea(mis_tareas)

    elif opcion == "4":
        break

    else:
        print("Selecciona una opción valida")