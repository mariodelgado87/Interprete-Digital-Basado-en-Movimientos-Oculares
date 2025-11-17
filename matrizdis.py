class Columna:
    def __init__(self):
        self.C = {}

    def insertar(self, pos, valor):
        self.C[pos] = valor


class Hoja:
    def __init__(self):
        self.H = {}

    def insertar(self, col, fila, valor):
        if col in self.H:
            self.H[col].insertar(fila, valor)
        else:
            c = Columna()
            c.insertar(fila, valor)
            self.H[col] = c
