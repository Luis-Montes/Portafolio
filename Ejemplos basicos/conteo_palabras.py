frase = input("Escribe una frase: ")
palabras = frase.split()
conteo = {}

for p in palabras:
    if p in conteo:
        conteo[p] += 1
    else:
        conteo[p] = 1

print("Resultado del conteo:", conteo)