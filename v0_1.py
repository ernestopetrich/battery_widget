import tkinter as tk
import psutil

class WidgetBateriaPerfecto:
    def __init__(self, root):
        self.root = root
        
        # --- Configuración de Ventana de Widget ---
        self.root.overrideredirect(True)      # Quita bordes y barra de título
        self.root.attributes("-topmost", True) # Siempre visible arriba
        self.root.attributes("-alpha", 0.05)   # Opacidad general del fondo

        # Dimensiones y posición
        self.width, self.height = 240, 110
        screen_width = self.root.winfo_screenwidth()
        screen_height = self.root.winfo_screenheight()
        x, y = screen_width - self.width - 20, screen_height - self.height - 60
        self.root.geometry(f"{self.width}x{self.height}+{x}+{y}")
        
        # --- SOLUCIÓN AL ERROR DE COLOR ---
        COLOR_INVISIBLE = "#000001"
        self.root.config(bg=COLOR_INVISIBLE)
        self.root.wm_attributes("-transparentcolor", COLOR_INVISIBLE)

        # Variables de arrastre y redimensión
        self.x_offset = 0
        self.y_offset = 0
        self.start_width = 0
        self.start_height = 0
        self.modo_redimensionar = False

        # --- El Lienzo (Canvas) del Fondo ---
        self.canvas = tk.Canvas(self.root, width=self.width, height=self.height, 
                                bg=COLOR_INVISIBLE, highlightthickness=0)
        self.canvas.pack(fill="both", expand=True)

        # Dibujamos el rectángulo redondeado perfecto
        self.dibujar_rectangulo_redondo(0, 0, self.width, self.height, radio=35, 
                                        fill="#ffffff", outline=COLOR_INVISIBLE, width=1)

        # --- 2. CONFIGURACIÓN VENTANA DE TEXTO (100% OPACA) ---
        self.ventana_texto = tk.Toplevel(self.root)
        self.ventana_texto.overrideredirect(True)
        self.ventana_texto.attributes("-topmost", True)
        self.ventana_texto.attributes("-alpha", 1.0)  # Letras totalmente sólidas
        self.ventana_texto.geometry(f"{self.width}x{self.height}+{x}+{y}")
        self.ventana_texto.config(bg=COLOR_INVISIBLE)
        self.ventana_texto.wm_attributes("-transparentcolor", COLOR_INVISIBLE)

        # TRUCO DE WINDOWS: Hace que la ventana de texto ignore los clics y pasen al fondo
        try:
            import ctypes
            # Constantes de Windows para ventanas transparentes a clics
            GWL_EXSTYLE = -20
            WS_EX_TRANSPARENT = 0x00000020
            hwnd = ctypes.windll.user32.GetParent(self.ventana_texto.winfo_id())
            style = ctypes.windll.user32.GetWindowLongW(hwnd, GWL_EXSTYLE)
            ctypes.windll.user32.SetWindowLongW(hwnd, GWL_EXSTYLE, style | WS_EX_TRANSPARENT)
        except:
            pass

        # Canvas de los textos
        self.canvas_texto = tk.Canvas(self.ventana_texto, width=self.width, height=self.height, 
                                      bg=COLOR_INVISIBLE, highlightthickness=0)
        self.canvas_texto.pack(fill="both", expand=True)

        # Componentes de Texto
        self.fuente_grande = ("Segoe UI Variable Display", 34, "bold")
        self.fuente_pequena = ("Segoe UI Variable Display", 11)

        # Dibujamos los textos sobre el canvas opaco
        self.texto_porcentaje = self.canvas_texto.create_text(self.width//2, 40, text="--%", 
                                                              font=self.fuente_grande, fill="#00ff7f")
        
        self.texto_tiempo = self.canvas_texto.create_text(self.width//2, 82, text="Calculando...", 
                                                          font=self.fuente_pequena, fill="#aaaaaa")

        # --- Eventos de Mouse (AHORA VINCULADOS AL CANVAS DE FONDO) ---
        self.canvas.bind("<Button-1>", self.evaluar_click)
        self.canvas.bind("<B1-Motion>", self.procesar_arrastre)
        self.canvas.bind("<Double-Button-1>", lambda e: self.root.quit())

        # Iniciar actualización
        self.actualizar_bateria()

    def dibujar_rectangulo_redondo(self, x1, y1, x2, y2, radio=20, **kwargs):
        puntos = [x1+radio, y1, x1+radio, y1, x2-radio, y1, x2-radio, y1, x2, y1,
                  x2, y1+radio, x2, y1+radio, x2, y2-radio, x2, y2-radio, x2, y2,
                  x2-radio, y2, x2-radio, y2, x1+radio, y2, x1+radio, y2, x1, y2,
                  x1, y2-radio, x1, y2-radio, x1, y1+radio, x1, y1+radio, x1, y1]
        return self.canvas.create_polygon(puntos, **kwargs, smooth=True)

    def evaluar_click(self, event):
        # Guardamos la posición inicial absoluta del mouse en la pantalla
        self.start_x_root = event.x_root
        self.start_y_root = event.y_root
        self.start_width = self.width
        self.start_height = self.height
        
        # Guardamos la posición inicial de las ventanas
        self.start_win_x = self.root.winfo_x()
        self.start_win_y = self.root.winfo_y()
        
        # Evaluamos si el clic cae en la esquina inferior derecha
        if event.x >= self.width - 25 and event.y >= self.height - 25:
            self.modo_redimensionar = True
        else:
            self.modo_redimensionar = False

    def procesar_arrastre(self, event):
        # Calculamos la distancia delta real recorrida por el mouse
        delta_x = event.x_root - self.start_x_root
        delta_y = event.y_root - self.start_y_root

        if self.modo_redimensionar:
            # --- MODO: CAMBIAR TAMAÑO ---
            self.width = max(160, self.start_width + delta_x)
            self.height = max(80, self.start_height + delta_y)
            
            # Aplicamos tamaños manteniendo la posición fija
            self.root.geometry(f"{self.width}x{self.height}+{self.start_win_x}+{self.start_win_y}")
            self.ventana_texto.geometry(f"{self.width}x{self.height}+{self.start_win_x}+{self.start_win_y}")
            
            # Redibujamos el polígono blanco
            self.canvas.delete("all")
            self.dibujar_rectangulo_redondo(0, 0, self.width, self.height, radio=35, 
                                            fill="#ffffff", outline="#000001", width=1)
            
            # Centramos los textos dinámicamente
            self.canvas_texto.coords(self.texto_porcentaje, self.width // 2, self.height * 0.36)
            self.canvas_texto.coords(self.texto_tiempo, self.width // 2, self.height * 0.74)
        else:
            # --- MODO: MOVER ---
            nuevo_x = self.start_win_x + delta_x
            nuevo_y = self.start_win_y + delta_y
            self.root.geometry(f"+{nuevo_x}+{nuevo_y}")
            self.ventana_texto.geometry(f"+{nuevo_x}+{nuevo_y}")

    def actualizar_bateria(self):
        bateria = psutil.sensors_battery()
        if bateria is None:
            self.canvas_texto.itemconfig(self.texto_porcentaje, text="--%", fill="#777777")
            self.canvas_texto.itemconfig(self.texto_tiempo, text="No detectada")
            return

        porcentaje = bateria.percent
        segundos_restantes = bateria.secsleft
        esta_enchufado = bateria.power_plugged

        self.canvas_texto.itemconfig(self.texto_porcentaje, text=f"{porcentaje}%")

        if esta_enchufado:
            self.canvas_texto.itemconfig(self.texto_porcentaje, fill="#00bfff") 
            texto_tiempo = "Cargando..." if porcentaje < 100 else "Cargada ✓"
            self.canvas_texto.itemconfig(self.texto_tiempo, fill="#00bfff")
        else:
            if porcentaje <= 20:
                self.canvas_texto.itemconfig(self.texto_porcentaje, fill="#ff4444") 
                self.canvas_texto.itemconfig(self.texto_tiempo, fill="#ff4444")
            else:
                self.canvas_texto.itemconfig(self.texto_porcentaje, fill="#00ff7f") 
                self.canvas_texto.itemconfig(self.texto_tiempo, fill="#aaaaaa")

            if segundos_restantes == psutil.POWER_TIME_UNKNOWN:
                texto_tiempo = "Calculando..."
            else:
                horas = segundos_restantes // 3600
                minutos = (segundos_restantes % 3600) // 60
                if horas == 0:
                    texto_tiempo = f"Quedan {minutos}m"
                else:    
                    texto_tiempo = f"Quedan {horas}h {minutos}m"

        self.canvas_texto.itemconfig(self.texto_tiempo, text=texto_tiempo)
        self.root.after(5000, self.actualizar_bateria)

if __name__ == "__main__":
    root = tk.Tk()
    app = WidgetBPerfecto = WidgetBateriaPerfecto(root)
    root.mainloop()