import json

def cargar_productos():
    try:
        with open("productos.json", "r", encoding="utf-8") as archivo:
            return json.load(archivo)
    except (FileNotFoundError, json.JSONDecodeError):
        with open("productos.json", "w") as archivo:
            json.dump([], archivo)
        return []

def actualiza_archivo(lista):
    with open("productos.json", "w", encoding="utf-8") as archivo:
        json.dump(lista, archivo, indent=4, ensure_ascii=False)

def ver_productos(lista):
    if len(lista) == 0:
        print("Aún no hay productos registrados.")
    else:
        for i, producto in enumerate(lista, start=1):
            print(f"{i}. {producto['nombre']} - ${producto['precio']:.2f} - Stock: {producto['stock']}")

def nuevo_producto(lista):
    producto_nombre = input("Agrega nombre del producto: ")

    while True:
        try:
            producto_precio = float(input("Ingresa el precio del producto: "))
            if producto_precio <= 0:
                print("El precio tiene que ser mayor a 0!")
            else:
                break
        except ValueError:
            print("Ingresa un precio valido")
    while True:
        try:
            producto_stock = int(input("Ingresa el numero de stock en almacen: "))
            if producto_stock < 0:
                print("El stock no puede ser un numero negativo!")
            else:
                break
        except ValueError:
            print("Ingresa un valor entero valido")

    nuevo_producto = {
        "nombre": producto_nombre,
        "precio": producto_precio,
        "stock": producto_stock
    }

    lista.append(nuevo_producto)
    actualiza_archivo(lista)
    print("Producto añadido al inventario!!")

def actualizar_producto(lista):
    if len(lista) == 0:
        print("No hay producto aún")
        return

    ver_productos(lista)
    print("\n")

    while True:
        try:
            producto_seleccionado = int(input("Selecciona el producto que deseas actualizar: ")) - 1
            if 0 <= producto_seleccionado < len(lista):
                break
            else:
                print("Error: Ese número de producto no existe.")
        except ValueError:
            print("Error: Ingresa un número válido.")


    print("Que deseas actualizar de: ", lista[producto_seleccionado]["nombre"])
    while True:
        print("1- Nombre: ", lista[producto_seleccionado]["nombre"])
        print("2- Precio: ", lista[producto_seleccionado]["precio"])
        print("3- Stock: ", lista[producto_seleccionado]["stock"])

        opcion = input("Que deseas actualizar?")

        if opcion == "1":
            nuevo_nombre = input("Ingresa el nuevo nombre del producto: ")
            lista[producto_seleccionado]["nombre"] = nuevo_nombre
            actualiza_archivo(lista)
            print("El nombre a sido actualizado")
            break

        elif opcion == "2":
            while True:
                try:
                    nuevo_precio = float(input("Ingresa el precio del producto: "))
                    if nuevo_precio <= 0:
                        print("El precio tiene que ser mayor a 0!")
                    else:
                        break
                except ValueError:
                    print("Ingresa un precio valido")
            lista[producto_seleccionado]["precio"] = nuevo_precio
            actualiza_archivo(lista)
            print("El precio del producto a sido actualizado")
            break

        elif opcion == "3":
            while True:
                try:
                    nuevo_stock = int(input("Ingresa el nuevo stock del producto: "))
                    if nuevo_stock < 0:
                        print("El stock no debe ser negativo!")
                    else:
                        break
                except ValueError:
                    print("Ingresa un stock valido")
            lista[producto_seleccionado]["stock"] = nuevo_stock
            actualiza_archivo(lista)
            print("El stock del producto a sido actualizado")
            break
        else:
            print("Ingresa una opcion valida")

def eliminar_producto(lista):
    if len(lista) == 0:
        print("No hay productos aún")
        return

    ver_productos(lista)

    while True:
        try:
            producto_seleccionado = int(input("Selecciona el producto que deseas eliminar: ")) - 1
            if 0 <= producto_seleccionado < len(lista):
                break
            else:
                print("Error: Ese número de producto no existe.")
        except ValueError:
            print("Error: Ingresa un número válido.")

    lista.pop(producto_seleccionado)
    actualiza_archivo(lista)
    print("El producto fue eliminado")




productos = cargar_productos()

while True:

    print("Bienvenido al CRUD de productos")
    print("---MENÚ---")
    print("1- Ver productos en la lista")
    print("2- Agregar en la lista")
    print("3- Actualizar algún producto de la lista")
    print("4- Eliminar un producto de la lista")
    print("5- Salir")

    opcion = input("Selecciona una opción: ")

    if opcion == "1":
        ver_productos(productos)
        print("\n")

    elif opcion == "2":
        nuevo_producto(productos)

    elif opcion == "3":
        actualizar_producto(productos)

    elif opcion == "4":
        eliminar_producto(productos)

    elif opcion == "5":
        print("Hasta pronto!")
        break

    else:
        print("Opcion no valida!")