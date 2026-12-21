
from PySide6.QtWidgets import (
    QMainWindow,
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QFrame,
    QCheckBox
)

from PySide6.QtCore import Qt, QRectF
from PySide6.QtGui import QPainter, QColor
from PySide6.QtWidgets import QMessageBox
from core.optimizer import Optimizer

class ToggleSwitch(QCheckBox):

    def __init__(self, parent=None):
        super().__init__(parent)

        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFixedSize(48, 26)
        self.setTristate(False)
        self.setFocusPolicy(Qt.FocusPolicy.NoFocus)

    def hitButton(self, pos):
        # Toda la superficie del interruptor responde al clic
        return self.rect().contains(pos)

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        # TRACK
        track_color = (
            QColor("#A855F7")
            if self.isChecked()
            else QColor("#30313D")
        )

        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(track_color)

        painter.drawRoundedRect(
            QRectF(1, 2, 46, 22),
            11,
            11
        )

        # THUMB
        painter.setBrush(QColor("#FFFFFF"))

        thumb_x = 26 if self.isChecked() else 4

        painter.drawEllipse(
            QRectF(thumb_x, 5, 16, 16)
        )

        painter.end()

class MainWindow(QMainWindow):

    def __init__(self):
        super().__init__()

        self.optimizer = Optimizer()

        self.setWindowTitle("Windows Optimizer")
        self.setMinimumSize(650, 520)
        self.resize(720, 580)

        self.init_ui()
        self.load_settings()

    def init_ui(self):

        central = QWidget()
        self.setCentralWidget(central)

        central.setStyleSheet("""
            QWidget {
                background-color: #101116;
                color: #F4F4F5;
                font-family: 'Segoe UI';
            }
        """)

        main_layout = QVBoxLayout(central)
        main_layout.setContentsMargins(32, 28, 32, 28)
        main_layout.setSpacing(22)

        # =========================
        # HEADER
        # =========================

        header = QHBoxLayout()

        title_layout = QVBoxLayout()
        title_layout.setSpacing(4)

        title = QLabel("Windows Optimizer")
        title.setStyleSheet("""
            font-size: 25px;
            font-weight: 700;
            color: #FFFFFF;
        """)

        subtitle = QLabel(
            "Optimizá los efectos visuales de Windows"
        )
        subtitle.setStyleSheet("""
            font-size: 12px;
            color: #92939F;
        """)

        title_layout.addWidget(title)
        title_layout.addWidget(subtitle)

        header.addLayout(title_layout)
        header.addStretch()

        version = QLabel("v1.0")
        version.setStyleSheet("""
            color: #A78BFA;
            background-color: #29213F;
            padding: 7px 12px;
            border-radius: 8px;
            font-weight: 600;
        """)

        header.addWidget(
            version,
            alignment=Qt.AlignmentFlag.AlignTop
        )

        main_layout.addLayout(header)

        # =========================
        # STATUS CARD
        # =========================

        status_card = QFrame()
        status_card.setStyleSheet("""
            QFrame {
                background-color: #1B1C24;
                border: 1px solid #292A35;
                border-radius: 14px;
            }
        """)

        status_layout = QHBoxLayout(status_card)
        status_layout.setContentsMargins(20, 18, 20, 18)

        status_text = QVBoxLayout()
        status_text.setSpacing(5)

        status_title = QLabel("Estado del sistema")
        status_title.setStyleSheet("""
            font-size: 14px;
            font-weight: 600;
            background: transparent;
            border: none;
        """)

        self.status_label = QLabel("Configuración pendiente")
        self.status_label.setStyleSheet("""
            color: #A1A1AA;
            font-size: 12px;
            background: transparent;
            border: none;
        """)

        status_text.addWidget(status_title)
        status_text.addWidget(self.status_label)

        status_layout.addLayout(status_text)
        status_layout.addStretch()

        self.status_indicator = QLabel("●")
        self.status_indicator.setStyleSheet("""
            color: #A78BFA;
            font-size: 20px;
            background: transparent;
            border: none;
        """)

        status_layout.addWidget(self.status_indicator)

        main_layout.addWidget(status_card)

        # =========================
        # SETTINGS TITLE
        # =========================

        settings_title = QLabel("EFECTOS VISUALES")
        settings_title.setStyleSheet("""
            color: #858694;
            font-size: 10px;
            font-weight: 700;
            letter-spacing: 1px;
            background: transparent;
            border: none;
        """)

        main_layout.addWidget(settings_title)

        # =========================
        # ANIMATIONS
        # =========================

        self.animations_card = self.create_setting_card(
            "Animaciones",
            "Desactiva las transiciones y animaciones de Windows.",
            "Activar animaciones"
        )

        main_layout.addWidget(self.animations_card)

        # =========================
        # TRANSPARENCY
        # =========================

        self.transparency_card = self.create_setting_card(
            "Transparencias",
            "Elimina los efectos de transparencia de ventanas y barra de tareas.",
            "Activar transparencias"
        )

        main_layout.addWidget(self.transparency_card)

        # =========================
        # FLEXIBLE SPACE
        # =========================

        main_layout.addStretch()

        # =========================
        # ACTIONS
        # =========================

        actions = QHBoxLayout()
        actions.setSpacing(12)

        self.restore_button = QPushButton("Restaurar")
        self.restore_button.setCursor(
            Qt.CursorShape.PointingHandCursor
        )

        self.restore_button.setStyleSheet("""
            QPushButton {
                background-color: #24252F;
                color: #D4D4D8;
                border: 1px solid #363743;
                border-radius: 9px;
                padding: 12px 20px;
            }

            QPushButton:hover {
                background-color: #30313D;
            }

            QPushButton:pressed {
                background-color: #1B1C24;
            }
        """)

        self.apply_button = QPushButton("Aplicar cambios")
        self.apply_button.setCursor(
            Qt.CursorShape.PointingHandCursor
        )

        self.apply_button.setStyleSheet("""
            QPushButton {
                background-color: #7C3AED;
                color: white;
                border: none;
                border-radius: 9px;
                padding: 12px 24px;
                font-weight: 600;
            }

            QPushButton:hover {
                background-color: #8B5CF6;
            }

            QPushButton:pressed {
                background-color: #6D28D9;
            }
        """)

        actions.addWidget(self.restore_button)
        actions.addStretch()
        actions.addWidget(self.apply_button)

        main_layout.addLayout(actions)

        # =========================
        # FOOTER
        # =========================

        footer = QLabel(
            "Windows Optimizer • Lightweight system utility"
        )

        footer.setAlignment(Qt.AlignmentFlag.AlignCenter)
        footer.setStyleSheet("""
            color: #60616D;
            font-size: 10px;
            background: transparent;
            border: none;
        """)

        main_layout.addSpacing(4)
        main_layout.addWidget(footer)

        # =========================
        # BUTTON EVENTS
        # =========================

        # Los toggles aplican el cambio inmediatamente.
        self.animations_toggle.toggled.connect(self.on_toggle_changed)
        self.transparency_toggle.toggled.connect(self.on_toggle_changed)

        self.apply_button.clicked.connect(
            lambda: self.apply_changes(show_message=True)
        )
        self.restore_button.clicked.connect(self.restore_settings)

    # =========================
    # SETTING CARD
    # =========================

    def create_setting_card(
        self,
        title,
        description,
        checkbox_text
    ):

        card = QFrame()
        card.setMinimumHeight(112)

        card.setStyleSheet("""
            QFrame {
                background-color: #1B1C24;
                border: 1px solid #292A35;
                border-radius: 12px;
            }
        """)

        layout = QHBoxLayout(card)
        layout.setContentsMargins(22, 18, 22, 18)
        layout.setSpacing(20)

        # TEXT
        text_layout = QVBoxLayout()
        text_layout.setSpacing(8)

        name = QLabel(title)
        name.setStyleSheet("""
            QLabel {
                color: #F4F4F5;
                font-size: 15px;
                font-weight: 600;
                background: transparent;
                border: none;
            }
        """)

        desc = QLabel(description)
        desc.setWordWrap(True)
        desc.setStyleSheet("""
            QLabel {
                color: #92939F;
                font-size: 12px;
                background: transparent;
                border: none;
            }
        """)

        text_layout.addWidget(name)
        text_layout.addWidget(desc)
        text_layout.addStretch()

        layout.addLayout(text_layout, 1)

        # SWITCH
        switch_container = QHBoxLayout()
        switch_container.setSpacing(10)

        toggle = ToggleSwitch()

        label = QLabel(checkbox_text)
        label.setStyleSheet("""
            QLabel {
                color: #D4D4D8;
                font-size: 11px;
                background: transparent;
                border: none;
            }
        """)

        switch_container.addWidget(toggle)
        switch_container.addWidget(label)

        layout.addLayout(switch_container)

        # REFERENCES
        if title == "Animaciones":
            self.animations_toggle = toggle

        elif title == "Transparencias":
            self.transparency_toggle = toggle

        return card

    # =========================
    # ACTIONS
    # =========================

    
    def load_settings(self):
        state = self.optimizer.get_state()

        # Evita que setChecked dispare la aplicación durante la carga o rollback.
        self.animations_toggle.blockSignals(True)
        self.transparency_toggle.blockSignals(True)
        try:
            self.animations_toggle.setChecked(state["animations"])
            self.transparency_toggle.setChecked(state["transparency"])
        finally:
            self.animations_toggle.blockSignals(False)
            self.transparency_toggle.blockSignals(False)

        self.status_label.setText("Configuración detectada")
        self.status_indicator.setStyleSheet(
            "color: #A78BFA; font-size: 20px;"
        )


    def on_toggle_changed(self, _checked):
        # Aplicación inmediata al cambiar cualquiera de los dos interruptores.
        self.apply_changes(show_message=False)

    def apply_changes(self, show_message=True):
        animations = self.animations_toggle.isChecked()
        transparency = self.transparency_toggle.isChecked()

        try:
            self.optimizer.apply(animations, transparency)
            actual_state = self.optimizer.get_state()

            if actual_state["animations"] != animations:
                raise RuntimeError(
                    "Windows no confirmó el estado solicitado de las animaciones."
                )
            if actual_state["transparency"] != transparency:
                raise RuntimeError(
                    "Windows no confirmó el estado solicitado de las transparencias."
                )

            self.status_label.setText("Cambios aplicados correctamente")
            self.status_indicator.setStyleSheet(
                "color: #22C55E; font-size: 20px;"
            )

            if show_message:
                QMessageBox.information(
                    self,
                    "Windows Optimizer",
                    "Los cambios se aplicaron correctamente."
                )

        except Exception as error:
            self.status_label.setText("Error al aplicar cambios")
            self.status_indicator.setStyleSheet(
                "color: #EF4444; font-size: 20px;"
            )
            self.load_settings()
            QMessageBox.critical(
                self,
                "Error",
                f"No se pudieron aplicar los cambios:\n\n{error}"
            )


    def restore_settings(self):

        try:
            self.optimizer.restore()

            self.load_settings()

            self.status_label.setText(
                "Configuración original restaurada"
            )

            self.status_indicator.setStyleSheet(
                "color: #22C55E; font-size: 20px;"
            )

            QMessageBox.information(
                self,
                "Windows Optimizer",
                "La configuración original fue restaurada."
            )

        except FileNotFoundError:

            QMessageBox.warning(
                self,
                "Windows Optimizer",
                "No hay una copia de seguridad disponible."
            )

        except Exception as error:

            QMessageBox.critical(
                self,
                "Error",
                f"No se pudo restaurar la configuración:\n\n{error}"
            )

            self.load_settings()

