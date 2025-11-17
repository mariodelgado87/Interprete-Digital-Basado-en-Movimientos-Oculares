import pyttsx3
from PIL import Image, ImageTk 
import queue
import tkinter as tk
import time
import threading
from seguimiento import EyeTracker  
from matrizdis import Hoja
from tkinter import font
from grafo import Grafo
# Se asume que 'Trie' está en Trie.py y tiene un método sugerir(prefijo)
# from Trie import Trie 

class TecladoApp:
    def __init__(self, root, trie):
        self.root = root
        self.trie = trie
        self.root.title("Teclado con Control Ocular")
        self.root.resizable(False, False)
        self.accion_realizada = False

        self.matriz = Hoja()
        self.botones_canvas = {} 

        # === INICIALIZACIÓN DEL GRAFO ===
        self.grafo = Grafo() 
        
        # Fuentes
        self.btn_font = font.Font(family="Arial", size=12, weight="bold")
        self.display_font = font.Font(family="Arial", size=18)
        self.suger_font = font.Font(family="Arial", size=14, slant="italic")

        # ==================== CANVAS PRINCIPAL CON FONDO ====================
        self.canvas_fondo = tk.Canvas(root, width=1500, height=580, highlightthickness=0)
        self.canvas_fondo.pack(fill="both", expand=True)

        # Cargar y ajustar imagen de fondo
        try:
            fondo_img = Image.open("fondo.jpg")
            fondo_img = fondo_img.resize((1500, 580), Image.LANCZOS)
            self.fondo_tk = ImageTk.PhotoImage(fondo_img)
            self.canvas_fondo.create_image(0, 0, image=self.fondo_tk, anchor="nw")
            print("✓ Fondo cargado correctamente")
        except Exception as e:
            print(f"⚠️ No se pudo cargar fondo.jpg: {e}")
            self.canvas_fondo.config(bg="#2c3e50")
        # ================================================================

        # Variables de texto
        self.texto_actual = ""
        self.sugerencias_actuales = []

        # Crear elementos visuales en el canvas
        self.crear_cuadro_texto()
        self.crear_area_sugerencias()
        self.crear_teclado()
        self.crear_etiqueta_estado()

        # Variables de seguimiento
        self.eye_tracker = EyeTracker()
        self.boton_actual = None
        self.tiempo_inicio_mirada = None
        self.tiempo_espera = 3.0
        
        # Sistema de voz con cola
        self.cola_voz = queue.Queue()
        self.voz_ocupada = False
        self.iniciar_sistema_voz()

        # Permitir teclado físico
        self.root.bind("<Key>", self.on_key_press)

        # Esperar a que la ventana esté lista
        self.root.after(100, self.iniciar_sistema_ocular)

    def crear_cuadro_texto(self):
        """Crea el área de texto principal sobre el canvas"""
        # Fondo del cuadro de texto
        self.canvas_fondo.create_rectangle(
            100, 20, 1400, 80,
            fill='#34495e', outline='#3498db', width=3,
            tags="texto_fondo"
        )
        
        # Texto
        self.texto_id = self.canvas_fondo.create_text(
            750, 50,
            text="",
            font=("Arial", 26, "bold"),
            fill='white',
            anchor=tk.CENTER,
            tags="texto_display"
        )

    def crear_area_sugerencias(self):
        """Crea el área de sugerencias sobre el canvas"""
        self.suger_elementos = []
        y_pos = 100
        x_inicial = 150
        ancho_suger = 280
        alto_suger = 60
        espacio = 10

        for i in range(4):
            x = x_inicial + i * (ancho_suger + espacio)
            
            # Fondo de la sugerencia
            rect = self.canvas_fondo.create_rectangle(
                x, y_pos, x + ancho_suger, y_pos + alto_suger,
                fill='#E0E0E0', outline='#3498db', width=2,
                tags=f"suger_{i}"
            )
            
            # Texto de la sugerencia
            texto = self.canvas_fondo.create_text(
                x + ancho_suger/2, y_pos + alto_suger/2,
                text="",
                font=("Arial", 20, "bold"),
                fill='blue',
                anchor=tk.CENTER,
                tags=f"suger_{i}"
            )
            
            # Eventos de click
            self.canvas_fondo.tag_bind(f"suger_{i}", "<Button-1>", 
                                       lambda e, idx=i: self.autocompletar_desde_click(idx))
            self.canvas_fondo.tag_bind(f"suger_{i}", "<Enter>", 
                                       lambda e, idx=i: self.hover_sugerencia(idx, True))
            self.canvas_fondo.tag_bind(f"suger_{i}", "<Leave>", 
                                       lambda e, idx=i: self.hover_sugerencia(idx, False))
            
            self.suger_elementos.append({'rect': rect, 'texto': texto})

    def crear_teclado(self):
        """Crea el teclado virtual sobre el canvas"""
        # Filas del teclado
        fila1 = ['1','2','3','4','5','6','7','8','9','0']
        fila2 = ['q','w','e','r','t','y','u','i','o','p']
        fila3 = ['a','s','d','f','g','h','j','k','l','ñ']
        fila4 = ['z','x','c','espacio','v','b','n','m','borrar','hablar']

        filas = [fila1, fila2, fila3, fila4]
        nombres_filas = ["A","B","C","D"]

        # Llenar matriz dispersa
        for i, fila in enumerate(filas):
            for j, valor in enumerate(fila):
                self.matriz.insertar(nombres_filas[i], j, valor)

        # Dimensiones de las teclas
        ancho_tecla = 140
        alto_tecla = 90
        espacio_x = 7
        espacio_y = 7
        y_inicial = 190

        # Crear teclas en el canvas
        for fila_idx, fila in enumerate(filas):
            # Calcular ancho total de la fila
            if fila_idx == 3:  # Última fila con botones especiales
                # 7 teclas normales + 1 espaciadora (2x) + 2 botones pequeños (0.5x cada uno)
                ancho_total = 7 * ancho_tecla + 2 * ancho_tecla + ancho_tecla + 9 * espacio_x
            else:
                ancho_total = len(fila) * ancho_tecla + (len(fila) - 1) * espacio_x
            
            x_inicial = (1500 - ancho_total) / 2
            x_actual = x_inicial
            
            for col_idx, valor in enumerate(fila):
                y = y_inicial + fila_idx * (alto_tecla + espacio_y)
                
                # Determinar ancho según el tipo de tecla
                if valor == 'espacio':
                    ancho_actual = ancho_tecla * 2  # Espaciadora doble
                elif valor in ['borrar', 'hablar']:
                    ancho_actual = ancho_tecla * 0.5  # Botones pequeños
                else:
                    ancho_actual = ancho_tecla  # Teclas normales
                
                # Crear rectángulo de la tecla
                rect = self.canvas_fondo.create_rectangle(
                    x_actual, y, x_actual + ancho_actual, y + alto_tecla,
                    fill='#B4CDCE', outline='#2980b9', width=2,
                    tags=f"tecla_{valor}"
                )
                
                # Texto de la tecla
                if valor == 'borrar':
                    texto_tecla = '⌫'  # Símbolo de retroceso
                    fuente = ("Arial", 24, "bold")  # Más grande para el símbolo
                elif valor == 'hablar':
                    texto_tecla = '🔊'  # Altavoz con sonido
                    fuente = ("Arial", 24, "bold")
                elif valor == 'espacio':
                    texto_tecla = '␣'  # Símbolo de espacio
                    fuente = ("Arial", 20, "bold")
                else:
                    texto_tecla = valor.upper()
                    fuente = ("Arial", 16, "bold")
                
                texto = self.canvas_fondo.create_text(
                    x_actual + ancho_actual/2, y + alto_tecla/2,
                    text=texto_tecla,
                    font=fuente,
                    fill='black',
                    anchor=tk.CENTER,
                    tags=f"tecla_{valor}"
                )
                
                # Eventos
                self.canvas_fondo.tag_bind(f"tecla_{valor}", "<Button-1>", 
                                           lambda e, v=valor: self.accion_tecla(v))
                self.canvas_fondo.tag_bind(f"tecla_{valor}", "<Enter>", 
                                           lambda e, v=valor: self.hover_tecla(v, True))
                self.canvas_fondo.tag_bind(f"tecla_{valor}", "<Leave>", 
                                           lambda e, v=valor: self.hover_tecla(v, False))
                
                self.botones_canvas[valor] = {'rect': rect, 'texto': texto, 'pos': (x_actual, y, ancho_actual, alto_tecla)}
                
                # Avanzar la posición X para la siguiente tecla
                x_actual += ancho_actual + espacio_x

    def crear_etiqueta_estado(self):
        """Crea la etiqueta de estado de la cámara"""
        self.estado_texto = "Inicializando cámara..."
        self.estado_id = self.canvas_fondo.create_text(
            750, 550,
            text=self.estado_texto,
            font=("Arial", 12, "bold"),
            fill='orange',
            anchor=tk.CENTER,
            tags="estado"
        )

    def actualizar_estado_camara(self, texto, color):
        """Actualiza el estado de la cámara"""
        self.canvas_fondo.itemconfig(self.estado_id, text=texto, fill=color)

    def hover_sugerencia(self, idx, entrar):
        """Efecto hover sobre sugerencias"""
        if entrar:
            self.canvas_fondo.itemconfig(self.suger_elementos[idx]['rect'], fill='#C0C0C0')
        else:
            self.canvas_fondo.itemconfig(self.suger_elementos[idx]['rect'], fill='#E0E0E0')

    def hover_tecla(self, valor, entrar):
        """Efecto hover sobre teclas"""
        if entrar:
            self.canvas_fondo.itemconfig(self.botones_canvas[valor]['rect'], fill='#9DBABB')
        else:
            self.canvas_fondo.itemconfig(self.botones_canvas[valor]['rect'], fill='#B4CDCE')

    def accion_tecla(self, valor):
        """Ejecuta la acción de una tecla"""
        if valor == 'borrar':
            self.borrar_uno()
        elif valor == 'hablar':
            self.hablar_texto()
        elif valor == 'espacio':
            self.insertar(' ')
        else:
            self.insertar(valor)

    def actualizar_texto_display(self):
        """Actualiza el texto mostrado en el canvas"""
        self.canvas_fondo.itemconfig(self.texto_id, text=self.texto_actual)

    def actualizar_sugerencias_display(self):
        """Actualiza las sugerencias mostradas"""
        for i, elem in enumerate(self.suger_elementos):
            if i < len(self.sugerencias_actuales):
                self.canvas_fondo.itemconfig(elem['texto'], text=self.sugerencias_actuales[i])
            else:
                self.canvas_fondo.itemconfig(elem['texto'], text="")

    def iniciar_sistema_ocular(self):
        # ... (código de inicialización de tracking sin cambios) ...
        self.root.update()
        
        window_width = self.root.winfo_width()
        window_height = self.root.winfo_height()
        
        self.cursor_window = tk.Toplevel(self.root)
        self.cursor_window.overrideredirect(True)
        self.cursor_window.attributes('-topmost', True)
        self.cursor_window.attributes('-transparentcolor', 'white')
        self.cursor_window.geometry(f"{window_width}x{window_height}+{self.root.winfo_x()}+{self.root.winfo_y()}")
        
        self.canvas = tk.Canvas(self.cursor_window, width=window_width, height=window_height,
                                 bg='white', highlightthickness=0)
        self.canvas.pack()
        
        center_x = window_width // 2
        center_y = window_height // 2
        radio = 15
        
        self.cursor_circle = self.canvas.create_oval(
            center_x-radio, center_y-radio, center_x+radio, center_y+radio,
            fill='red', outline='darkred', width=3
        )
        self.progress_circle = self.canvas.create_oval(
            center_x-radio-5, center_y-radio-5, center_x+radio+5, center_y+radio+5,
            fill='', outline='lime', width=0
        )
        
        try:
            resultado = self.eye_tracker.start_tracking(self.actualizar_cursor)
            if resultado:
                self.tracking_activo = True
            else:
                raise Exception("No se pudo iniciar la cámara")
        except Exception as e:
            print(f"❌ Error al iniciar tracking: {e}")
            self.actualizar_estado_camara("⚠️ Error: No se puede iniciar la cámara - Usa el teclado físico", "red")
            self.tracking_activo = False
            self.cursor_window.destroy()
        
        if hasattr(self, 'tracking_activo') and self.tracking_activo:
            self.verificar_mirada()

    def actualizar_cursor(self, gaze_x, gaze_y):
        # ... (código de actualización del cursor sin cambios) ...
        try:
            window_width = self.root.winfo_width()
            window_height = self.root.winfo_height()
            
            x = int(gaze_x * window_width)
            y = int(gaze_y * window_height)
            
            radio = 15
            self.canvas.coords(self.cursor_circle, x-radio, y-radio, x+radio, y+radio)
            self.canvas.coords(self.progress_circle, x-radio-5, y-radio-5, x+radio+5, y+radio+5)
            
            self.cursor_window.geometry(f"+{self.root.winfo_x()}+{self.root.winfo_y()}")
            
            if not hasattr(self, 'camara_ok'):
                self.camara_ok = True
                self.actualizar_estado_camara("✓ Cámara activa - Mueve tus ojos", "green")
        except Exception as e:
            print(f"Error actualizando cursor: {e}")

    def verificar_mirada(self):
        # ... (código de verificación y acción de mirada sin cambios) ...
        if not hasattr(self, 'tracking_activo') or not self.tracking_activo:
            return

        try:
            coords = self.canvas.coords(self.cursor_circle)
            if len(coords) != 4:
                self.root.after(100, self.verificar_mirada)
                return

            cursor_x = (coords[0] + coords[2]) / 2
            cursor_y = (coords[1] + coords[3]) / 2

            boton_encontrado = None

            # 1) Comprobar sugerencias primero (prioridad)
            for idx, elem in enumerate(self.suger_elementos):
                bbox = self.canvas_fondo.bbox(elem['rect'])
                if bbox:
                    x1, y1, x2, y2 = bbox
                    if x1 <= cursor_x <= x2 and y1 <= cursor_y <= y2:
                        boton_encontrado = ('sugerencia', idx)
                        break

            # 2) Si no está sobre sugerencia, comprobar botones del teclado
            if not boton_encontrado:
                for valor, elem in self.botones_canvas.items():
                    bbox = self.canvas_fondo.bbox(elem['rect'])
                    if bbox:
                        x1, y1, x2, y2 = bbox
                        if x1 <= cursor_x <= x2 and y1 <= cursor_y <= y2:
                            boton_encontrado = (valor,)
                            break

            # Si hay un objetivo detectado
            if boton_encontrado:
                if self.boton_actual != boton_encontrado:
                    # Restaurar visual anterior
                    if self.boton_actual:
                        if isinstance(self.boton_actual, tuple) and self.boton_actual[0] == 'sugerencia':
                            idx = self.boton_actual[1]
                            self.canvas_fondo.itemconfig(self.suger_elementos[idx]['rect'], fill='#E0E0E0')
                        else:
                            valor = self.boton_actual[0]
                            if valor in self.botones_canvas:
                                self.canvas_fondo.itemconfig(self.botones_canvas[valor]['rect'], fill='#B4CDCE')

                    # Actualizar objetivo
                    self.boton_actual = boton_encontrado
                    self.tiempo_inicio_mirada = time.time()
                    self.accion_realizada = False
                    
                    # Marcar visual
                    if boton_encontrado[0] == 'sugerencia':
                        idx = boton_encontrado[1]
                        self.canvas_fondo.itemconfig(self.suger_elementos[idx]['rect'], fill='#FFD700')
                    else:
                        valor = boton_encontrado[0]
                        self.canvas_fondo.itemconfig(self.botones_canvas[valor]['rect'], fill='#7FB3B5')
                    
                    self.canvas.itemconfig(self.progress_circle, width=0)
                else:
                    # Mismo objetivo: calcular progreso
                    tiempo_transcurrido = time.time() - (self.tiempo_inicio_mirada or time.time())
                    progreso = min(tiempo_transcurrido / self.tiempo_espera, 1.0)
                    ancho = int(progreso * 6)
                    self.canvas.itemconfig(self.progress_circle, width=ancho)

                    if tiempo_transcurrido >= self.tiempo_espera and not self.accion_realizada:
                        # Ejecutar acción
                        if boton_encontrado[0] == 'sugerencia':
                            idx = boton_encontrado[1]
                            if idx < len(self.sugerencias_actuales):
                                # Usar el método modificado para autocompletar
                                self.autocompletar_desde_click(idx)
                                print(f"Autocompletado por mirada: {self.sugerencias_actuales[idx]}")
                        else:
                            valor = boton_encontrado[0]
                            if valor == 'borrar':
                                self.borrar_uno()
                            elif valor == 'hablar':
                                self.hablar_texto()
                            else:
                                self.insertar(valor)

                        self.accion_realizada = True
                        
                        # Restaurar visual
                        if boton_encontrado[0] == 'sugerencia':
                            idx = boton_encontrado[1]
                            self.canvas_fondo.itemconfig(self.suger_elementos[idx]['rect'], fill='#E0E0E0')
                        else:
                            valor = boton_encontrado[0]
                            if valor in self.botones_canvas:
                                self.canvas_fondo.itemconfig(self.botones_canvas[valor]['rect'], fill='#B4CDCE')
                        
                        self.boton_actual = None
                        self.tiempo_inicio_mirada = None
                        self.canvas.itemconfig(self.progress_circle, width=0)
            else:
                # Limpiar estado
                if self.boton_actual:
                    if isinstance(self.boton_actual, tuple) and self.boton_actual[0] == 'sugerencia':
                        idx = self.boton_actual[1]
                        self.canvas_fondo.itemconfig(self.suger_elementos[idx]['rect'], fill='#E0E0E0')
                    else:
                        valor = self.boton_actual[0]
                        if valor in self.botones_canvas:
                            self.canvas_fondo.itemconfig(self.botones_canvas[valor]['rect'], fill='#B4CDCE')
                
                self.boton_actual = None
                self.tiempo_inicio_mirada = None
                self.canvas.itemconfig(self.progress_circle, width=0)

        except Exception as e:
            print(f"Error en verificar_mirada: {e}")

        self.root.after(100, self.verificar_mirada)

    def iniciar_sistema_voz(self):
        # ... (código de worker de voz sin cambios) ...
        def worker_voz():
            print("✓ Worker de voz iniciado")
            while True:
                try:
                    mensaje = self.cola_voz.get()
                    
                    if mensaje == "STOP":
                        print("Worker de voz detenido")
                        break
                    
                    if mensaje:
                        print(f"🔊 Leyendo: {mensaje}")
                        self.voz_ocupada = True
                        
                        # Cambiar color del fondo del texto
                        self.root.after(0, lambda: self.canvas_fondo.itemconfig(
                            self.canvas_fondo.find_withtag("texto_fondo")[0], fill='lightgreen'))
                        
                        try:
                            engine = pyttsx3.init()
                            engine.setProperty('rate', 120)
                            engine.setProperty('volume', 1.0)
                            engine.say(mensaje)
                            engine.runAndWait()
                            engine.stop()
                            del engine
                            print("✓ Reproducción completada")
                        except Exception as e:
                            print(f"❌ Error en reproducción: {e}")
                        
                        # Restaurar color
                        self.root.after(0, lambda: self.canvas_fondo.itemconfig(
                            self.canvas_fondo.find_withtag("texto_fondo")[0], fill='#34495e'))
                        self.voz_ocupada = False
                    
                    self.cola_voz.task_done()
                except Exception as e:
                    print(f"❌ Error en worker de voz: {e}")
                    self.voz_ocupada = False
        
        thread = threading.Thread(target=worker_voz, daemon=True)
        thread.start()

    def insertar(self, car):
        # Convertir 'espacio' a un espacio real
        if car == 'espacio':
            car = ' '
        self.texto_actual += car
        self.actualizar_texto_display()
        self.actualizar_sugerencia()

    def borrar_uno(self):
        if self.texto_actual:
            self.texto_actual = self.texto_actual[:-1]
            self.actualizar_texto_display()
            self.actualizar_sugerencia()

    # ====================================================
    # === MÉTODO MODIFICADO 1: hablar_texto (Registro en Grafo) ===
    # ====================================================
    def hablar_texto(self):
        """
        Lee en voz alta el texto del cuadro y, crucialmente, 
        REGISTRA LA FRASE COMPLETA EN EL GRAFO.
        """
        texto = self.texto_actual.strip()
        
        if not texto:
            print("⚠️ No hay texto para leer")
            self.canvas_fondo.itemconfig(self.canvas_fondo.find_withtag("texto_fondo")[0], fill='yellow')
            self.root.after(200, lambda: self.canvas_fondo.itemconfig(
                self.canvas_fondo.find_withtag("texto_fondo")[0], fill='#34495e'))
            return
        
        # === ACCIÓN CLAVE: REGISTRAR LA FRASE EN EL GRAFO ===
        self.grafo.registrar_frase(texto)
        print(f"✅ Frase registrada en el grafo: '{texto}'")
        
        if self.voz_ocupada:
            print("⚠️ Esperando a que termine la reproducción actual...")
            return
            
        print(f"📝 Agregando a cola: {texto}")
        self.cola_voz.put(texto)

    # ====================================================
    # === MÉTODO MODIFICADO 2: actualizar_sugerencia (Lógica Grafo/Trie) ===
    # ====================================================
    def actualizar_sugerencia(self):
        """
        Alterna la lógica de sugerencia:
        - Si termina en espacio ('amigo '): usa GRAFO por peso.
        - Si no termina en espacio ('amigo c'): usa TRIE por prefijo.
        """
        texto_completo = self.texto_actual.lower()
        
        palabras = texto_completo.split()
        
        # 1. Caso sin texto o con solo un espacio
        if not texto_completo or (not palabras and texto_completo == ' '):
            self.sugerencias_actuales = []
            self.actualizar_sugerencias_display()
            return

        # 2. Caso TRIE (Escribiendo una palabra o después de un espacio y una letra: 'amigo h')
        if not texto_completo.endswith(' '):
            prefijo = palabras[-1] 
            
            sugerencias = self.trie.sugerir(prefijo)
        
        # 3. Caso GRAFO (Después de un espacio: 'amigo ')
        else:
            palabra_anterior = palabras[-1] if palabras else ""
            
            if palabra_anterior:
                sugerencias = self.grafo.sugerir_por_peso(palabra_anterior)
            else:
                sugerencias = [] # Solo hay espacios iniciales
        
        # 4. Actualizar display
        self.sugerencias_actuales = sugerencias[:4]
        self.actualizar_sugerencias_display()

    # ====================================================
    # === MÉTODO MODIFICADO 3: autocompletar_desde_click (Manejo de espacio) ===
    # ====================================================
    def autocompletar_desde_click(self, idx):
        if idx < len(self.sugerencias_actuales):
            palabra = self.sugerencias_actuales[idx]
            if palabra:
                palabras = self.texto_actual.split()
                
                # Reemplazar la última palabra (Modo TRIE: 'ami' -> 'amigo')
                if palabras and not self.texto_actual.endswith(' '):
                    palabras[-1] = palabra
                    self.texto_actual = ' '.join(palabras) + ' ' # Añade espacio después del autocompletado
                # Añadir la palabra (Modo GRAFO: 'amigo ' -> 'amigo como')
                elif self.texto_actual.endswith(' '):
                    # Si el texto ya tiene un espacio al final, solo se agrega la nueva palabra y otro espacio.
                    self.texto_actual += palabra + ' '
                else:
                    # Caso inicial con texto vacío o solo la palabra autocompletada
                    self.texto_actual = palabra + ' '
                
                self.actualizar_texto_display()
                self.actualizar_sugerencia()

    def on_key_press(self, event):
        if len(event.char) == 1 and (event.char.isalnum() or event.char.lower() == 'ñ'):
            self.insertar(event.char)
        elif event.keysym == "BackSpace":
            self.borrar_uno()
        elif event.keysym == "space":
            self.insertar(' ')

    def cerrar(self):
        """Cierra la aplicación y libera recursos"""
        self.cola_voz.put("STOP")
        self.eye_tracker.stop()
        if hasattr(self, 'cursor_window'):
            self.cursor_window.destroy()
        self.root.destroy()