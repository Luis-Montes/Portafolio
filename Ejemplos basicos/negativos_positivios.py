numero = [12, -5, 0, 4, -1, 0, 8, -9]
positivos = []
negativos = []

for n in numero:
    if n < 0:
        negativos.append(n)
    elif n > 0:
        positivos.append(n)

print(positivos)
print(negativos)