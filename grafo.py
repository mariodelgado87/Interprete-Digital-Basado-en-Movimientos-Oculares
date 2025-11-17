

class Grafo:
    def __init__(self):
        # Estructura: { palabra : { palabra_siguiente : peso } }
        self.adyacencia = {}

    def agregar_arista(self, origen, destino):
        """Crea o incrementa una relación origen → destino."""
        if origen not in self.adyacencia:
            self.adyacencia[origen] = {}

        if destino not in self.adyacencia[origen]:
            self.adyacencia[origen][destino] = 1
        else:
            self.adyacencia[origen][destino] += 1

    def registrar_frase(self, frase):
        """
        Procesa una frase completa y crea enlaces entre
        palabras consecutivas, incrementando sus pesos.
        """
        # Limpieza simple para asegurar minúsculas y solo letras/espacios
        palabras = frase.strip().lower()
        palabras = ''.join(c for c in palabras if c.isalnum() or c.isspace()).split()

        if not palabras:
            return

        # Crear aristas entre pares consecutivos
        for i in range(len(palabras) - 1):
            origen = palabras[i]
            destino = palabras[i + 1]
            self.agregar_arista(origen, destino)

        # Asegurar que la última palabra exista como nodo
        ultima = palabras[-1]
        if ultima not in self.adyacencia:
            self.adyacencia[ultima] = {}

    # === NUEVO MÉTODO PARA SUGERIR POR PESO ===
    def sugerir_por_peso(self, palabra_anterior):
        """
        Devuelve las palabras siguientes más probables (por peso) para la 
        palabra anterior dada.
        """
        if palabra_anterior not in self.adyacencia:
            return []
        
        # Obtener los vecinos y sus pesos (ej: {'como': 2, 'te': 1})
        siguientes = self.adyacencia[palabra_anterior]
        
        # Convertir a lista de tuplas (palabra, peso) y ordenar por peso descendente
        sugerencias_ordenadas = sorted(siguientes.items(), key=lambda item: item[1], reverse=True)
        
        # Devolver solo la lista de palabras
        return [palabra for palabra, peso in sugerencias_ordenadas]

    def imprimir(self):
        """Muestra el grafo completo (para depuración)."""
        for origen, destinos in self.adyacencia.items():
            print(f"[{origen}] -> ", end="")
            for destino, peso in destinos.items():
                print(f"{destino}({peso}) -> ", end="")
            print("NULL")