import tkinter as tk
from interfaz import TecladoApp
from arboltrie import Trie

def cargar_trie_desde_archivo(nombre):
    trie = Trie()
    try:
        with open(nombre, "r", encoding="utf-8") as archivo:
            for linea in archivo:
                palabra = linea.strip()
                if palabra:
                    trie.insertar(palabra)
        print(f"Diccionario cargado correctamente desde {nombre}")
    except FileNotFoundError:
        print(f"⚠️ No se encontró el archivo {nombre}. Se usarán palabras por defecto.")
        for palabra in ["hola","holanda","hombre","amigo","amor","animal",
                        "casa","casita","caso","cazar","perro","persona"]:
            trie.insertar(palabra)
    return trie


if __name__ == "__main__":   
    try:
        root = tk.Tk()
        trie = cargar_trie_desde_archivo("palabras.txt")
        app = TecladoApp(root, trie)
        
        root.protocol("WM_DELETE_WINDOW", app.cerrar)
        
        root.mainloop()
        
    except Exception as e:
        print(f"\n❌ ERROR CRÍTICO: {e}")
        import traceback
        traceback.print_exc()
        input("\nPresiona ENTER para cerrar...")
    
    print("\n✓ Aplicación cerrada correctamente")