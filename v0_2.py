import sys
import ctypes  
from PyQt6.QtCore import Qt, QTimer, QPoint
from PyQt6.QtWidgets import QApplication, QWidget, QVBoxLayout, QLabel
from PyQt6.QtGui import QFont, QRegion, QPainter, QPainterPath, QColor, QPen
from BlurWindow.blurWindow import blur
import psutil

class WidgetBateriaBlur(QWidget):
    def __init__(self):
        super().__init__()
        
        # --- 1. CONFIGURACIÓN DE VENTANA MODERNA ---
        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint |  
            Qt.WindowType.WindowStaysOnTopHint | 
            Qt.WindowType.NoDropShadowWindowHint | 
            Qt.WindowType.SubWindow              
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)

        # Dimensiones y posición inicial
        self.width_w, self.height_w = 240, 110
        self.resize(self.width_w, self.height_w)
        
        # Posicionar abajo a la derecha de la pantalla
        pantalla = QApplication.primaryScreen().geometry()
        x = pantalla.width() - self.width_w - 20
        y = pantalla.height() - self.height_w - 60
        self.move(x, y)

        # Variables para arrastrar y redimensionar
        self.drag_position = QPoint()
        self.modo_redimensionar = False
        self.start_geometry = None

        # --- Variables para la Animación ---
        self.contador_puntos = 0
        self.animando = False

        # --- 2. ACTIVAR BLUR NATIVO ---
        blur(self.winId(), Acrylic=True, hexColor="#22222200", Dark=True)

        # Fuerza esquinas redondeadas en el DWM de Windows
        DWMWA_WINDOW_CORNER_PREFERENCE = 33
        DWMWCP_ROUND = ctypes.c_int(2)  
        ctypes.windll.dwmapi.DwmSetWindowAttribute(int(self.winId()), DWMWA_WINDOW_CORNER_PREFERENCE, ctypes.byref(DWMWCP_ROUND), ctypes.sizeof(DWMWCP_ROUND))

        # --- 3. DISEÑO DE LA INTERFAZ ---
        layout = QVBoxLayout()
        layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.setContentsMargins(15, 10, 15, 10)
        layout.setSpacing(2)

        fuente_grande = QFont("Segoe UI Variable Display", 34, QFont.Weight.Bold)
        fuente_pequena = QFont("Segoe UI Variable Display", 11, QFont.Weight.Bold)

        self.lbl_porcentaje = QLabel("--%")
        self.lbl_porcentaje.setFont(fuente_grande)
        self.lbl_porcentaje.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.lbl_porcentaje.setStyleSheet("color: #00ff7f; background: transparent;")
        layout.addWidget(self.lbl_porcentaje)

        self.lbl_tiempo = QLabel("Calculando...")
        self.lbl_tiempo.setFont(fuente_pequena)
        self.lbl_tiempo.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.lbl_tiempo.setStyleSheet("color: #aaaaaa; background: transparent;")
        layout.addWidget(self.lbl_tiempo)

        self.setLayout(layout)

        # --- 4. TIMERS DE CONTROL ---
        # Timer principal para consultar el estado de la batería (Cada 5 segundos)
        self.timer = QTimer()
        self.timer.timeout.connect(self.actualizar_bateria)
        self.timer.start(5000)

        # TIMER DE ANIMACIÓN: Corre cada 500ms para mover los puntitos
        self.timer_animacion = QTimer()
        self.timer_animacion.timeout.connect(self.animar_texto_carga)

        # Primera carga de datos
        self.actualizar_bateria()

    # --- 5. LÓGICA DE ANIMACIÓN ---
    def animar_texto_carga(self):
        """Hace que los puntitos del 'Cargando' avancen cíclicamente"""
        self.contador_puntos = (self.contador_puntos + 1) % 4
        puntitos = "." * self.contador_puntos
        # Mantiene el espacio alineado al centro para que el texto no zapatee al cambiar
        self.lbl_tiempo.setText(f"Cargando{puntitos:<3}")

    # --- 6. RENDERIZADO Y CAPTURA DE CLICS ---
    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        path = QPainterPath()
        path.addRoundedRect(1, 1, self.width() - 2, self.height() - 2, 12, 12)  
        painter.fillPath(path, QColor(255, 255, 255, 5))
        pen = QPen(QColor(255, 255, 255, 15), 1)
        painter.setPen(pen)
        painter.drawPath(path)
        painter.end()

    def resizeEvent(self, event):
        super().resizeEvent(event)
        path = QPainterPath()
        path.addRoundedRect(0, 0, self.width(), self.height(), 12, 12)
        region = QRegion(path.toFillPolygon().toPolygon())
        self.setMask(region)

    # --- 7. INTERACTIVIDAD (Mover y Redimensionar) ---
    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.drag_position = event.globalPosition().toPoint()
            self.start_geometry = self.geometry()
            
            if event.position().x() >= self.width() - 25 and event.position().y() >= self.height() - 25:
                self.modo_redimensionar = True
            else:
                self.modo_redimensionar = False
            event.accept()

    def mouseMoveEvent(self, event):
        if self.start_geometry is None:
            return
        if event.buttons() == Qt.MouseButton.LeftButton:
            delta = event.globalPosition().toPoint() - self.drag_position
            if self.modo_redimensionar:
                nuevo_ancho = max(160, self.start_geometry.width() + delta.x())
                nuevo_alto = max(80, self.start_geometry.height() + delta.y())
                self.setGeometry(self.start_geometry.x(), self.start_geometry.y(), nuevo_ancho, nuevo_alto)
            else:
                self.move(self.start_geometry.topLeft() + delta)
            event.accept()

    def mouseDoubleClickEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            QApplication.quit()

    # --- 8. CÓMPUTO DE BATERÍA ---
    def actualizar_bateria(self):
        bateria = psutil.sensors_battery()
        if bateria is None:
            self.lbl_porcentaje.setText("--%")
            self.lbl_tiempo.setText("No detectada")
            # Apaga la animación si no hay batería válida
            self.timer_animacion.stop()
            self.animando = False
            return

        porcentaje = bateria.percent
        segundos_restantes = bateria.secsleft
        esta_enchufado = bateria.power_plugged

        self.lbl_porcentaje.setText(f"{porcentaje}%")

        if esta_enchufado:
            self.lbl_porcentaje.setStyleSheet("color: #00bfff; background: transparent;")
            self.lbl_tiempo.setStyleSheet("color: #aaaaaa; background: transparent;")
            
            if porcentaje < 100:
                # Si está cargando y el timer de animación no arrancó, lo encendemos
                if not self.animando:
                    self.timer_animacion.start(500) # Actualiza los puntitos cada medio segundo
                    self.animando = True
            else:
                # Si ya llegó al 100%, frenamos los puntos y fijamos el texto
                self.timer_animacion.stop()
                self.animando = False
                self.lbl_tiempo.setText("Cargada ✓")
        else:
            # Si se desenchufa, matamos la animación inmediatamente
            if self.animando:
                self.timer_animacion.stop()
                self.animando = False

            if porcentaje <= 20:
                self.lbl_porcentaje.setStyleSheet("color: #ff4444; background: transparent;")
                self.lbl_tiempo.setStyleSheet("color: #ff4444; background: transparent;")
            else:
                self.lbl_porcentaje.setStyleSheet("color: #00ff7f; background: transparent;")
                self.lbl_tiempo.setStyleSheet("color: #aaaaaa; background: transparent;")

            if segundos_restantes == psutil.POWER_TIME_UNKNOWN:
                self.lbl_tiempo.setText("Calculando...")
            else:
                horas = segundos_restantes // 3600
                minutos = (segundos_restantes % 3600) // 60
                texto_tiempo = f"Quedan {minutos}m" if horas == 0 else f"Quedan {horas}h {minutos}m"
                self.lbl_tiempo.setText(texto_tiempo)

if __name__ == "__main__":
    app = QApplication(sys.argv)
    widget = WidgetBateriaBlur()
    widget.show()
    sys.exit(app.exec())