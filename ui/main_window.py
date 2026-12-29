import sys

from PySide6.QtGui import QIcon, QPainter, QColor, QPen
from PySide6.QtCore import Qt, QRectF, QTimer, QThread, Signal
from PySide6.QtWidgets import (
    QMainWindow,
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QFrame,
    QCheckBox,
    QMessageBox,
)

from core.optimizer import Optimizer
from version import APP_VERSION
from updater.update_manager import (
    UpdateCheckWorker,
    UpdateDownloadWorker,
    launch_installer,
)
from pathlib import Path


class ToggleSwitch(QCheckBox):

    def __init__(self, parent=None):
        super().__init__(parent)

        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFixedSize(48, 26)
        self.setTristate(False)
        self.setFocusPolicy(Qt.FocusPolicy.NoFocus)

        self.loading = False
        self.angle = 0

        self.timer = QTimer(self)
        self.timer.timeout.connect(self.animate_spinner)

    def hitButton(self, pos):
        return self.rect().contains(pos)

    def set_loading(self, loading):
        self.loading = loading

        if loading:
            self.timer.start(40)
        else:
            self.timer.stop()
            self.angle = 0

        self.update()

    def animate_spinner(self):
        self.angle = (self.angle + 30) % 360
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        track_color = (
            QColor("#8B5CF6")
            if self.isChecked()
            else QColor("#343541")
        )

        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(track_color)
        painter.drawRoundedRect(QRectF(1, 2, 46, 22), 11, 11)

        thumb_x = 26 if self.isChecked() else 4

        if self.loading:
            # Indicador giratorio dentro del círculo.
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.setPen(
                QPen(QColor("#FFFFFF"), 2.2)
            )

            painter.drawArc(
                QRectF(thumb_x + 2, 7, 12, 12),
                self.angle * 16,
                250 * 16
            )

        else:
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(QColor("#FFFFFF"))
            painter.drawEllipse(
                QRectF(thumb_x, 5, 16, 16)
            )

        painter.end()


class ApplyWorker(QThread):

    finished_successfully = Signal(dict)
    failed = Signal(str)

    def __init__(self, optimizer, animations, transparency):
        super().__init__()

        self.optimizer = optimizer
        self.animations = animations
        self.transparency = transparency

    def run(self):
        try:
            self.optimizer.apply(
                self.animations,
                self.transparency
            )

            actual_state = self.optimizer.get_state()

            if actual_state["animations"] != self.animations:
                raise RuntimeError(
                    "Windows no confirmó el estado de las animaciones."
                )

            if actual_state["transparency"] != self.transparency:
                raise RuntimeError(
                    "Windows no confirmó el estado de las transparencias."
                )

            self.finished_successfully.emit(actual_state)

        except Exception as error:
            self.failed.emit(str(error))


class MainWindow(QMainWindow):

    def __init__(self):
        super().__init__()

        self.optimizer = Optimizer()

        self.setWindowTitle("Windows Optimizer")
        icon_path = self.resource_path("assets/windowsOptimizer.ico")
        self.setWindowIcon(QIcon(str(icon_path)))
        self.setMinimumSize(680, 560)
        self.resize(760, 620)

        self.init_ui()
        self.load_settings()

    def resource_path(self, relative_path):
        if getattr(sys, "frozen", False):
            base_path = Path(sys._MEIPASS)
        else:
            base_path = Path(__file__).resolve().parent.parent
        return base_path / relative_path

    def init_ui(self):
        central = QWidget()
        self.setCentralWidget(central)
        central.setObjectName("central")
        central.setStyleSheet("""
            QWidget#central {
                background-color: #111116;
                color: #F4F4F5;
                font-family: 'Segoe UI';
            }
            QLabel {
                background: transparent;
                border: none;
            }
        """)

        main_layout = QVBoxLayout(central)
        main_layout.setContentsMargins(34, 30, 34, 26)
        main_layout.setSpacing(0)

        # HEADER
        header = QHBoxLayout()
        header.setSpacing(14)

        app_mark = QLabel("W")
        app_mark.setFixedSize(42, 42)
        app_mark.setAlignment(Qt.AlignmentFlag.AlignCenter)
        app_mark.setStyleSheet("""
            QLabel {
                background-color: #8B5CF6;
                color: white;
                border-radius: 12px;
                font-size: 21px;
                font-weight: 800;
            }
        """)
        header.addWidget(app_mark)

        title_layout = QVBoxLayout()
        title_layout.setSpacing(3)

        title = QLabel("Windows Optimizer")
        title.setStyleSheet("""
            font-size: 23px;
            font-weight: 700;
            color: #FAFAFA;
        """)

        subtitle = QLabel("Personalizá el rendimiento visual de Windows")
        subtitle.setStyleSheet("font-size: 12px; color: #92929F;")

        title_layout.addWidget(title)
        title_layout.addWidget(subtitle)
        header.addLayout(title_layout)
        header.addStretch()

        version = QLabel(f"v{APP_VERSION}")
        version.setAlignment(Qt.AlignmentFlag.AlignCenter)
        version.setStyleSheet("""
            QLabel {
                color: #C4B5FD;
                background-color: #29213F;
                border: 1px solid #40305F;
                border-radius: 8px;
                padding: 7px 12px;
                font-size: 11px;
                font-weight: 700;
            }
        """)
        header.addWidget(version, alignment=Qt.AlignmentFlag.AlignTop)
        main_layout.addLayout(header)
        main_layout.addSpacing(28)

        # SYSTEM STATUS
        status_card = QFrame()
        status_card.setObjectName("statusCard")
        status_card.setStyleSheet("""
            QFrame#statusCard {
                background-color: #1A1A22;
                border: 1px solid #2B2B36;
                border-radius: 13px;
            }
        """)

        status_layout = QHBoxLayout(status_card)
        status_layout.setContentsMargins(18, 15, 18, 15)
        status_layout.setSpacing(12)

        status_dot = QLabel("●")
        status_dot.setStyleSheet("color: #A78BFA; font-size: 17px;")
        status_layout.addWidget(status_dot)

        status_text = QVBoxLayout()
        status_text.setSpacing(3)

        status_title = QLabel("Estado del sistema")
        status_title.setStyleSheet("font-size: 13px; font-weight: 650; color: #F4F4F5;")

        self.status_label = QLabel("Detectando configuración...")
        self.status_label.setStyleSheet("font-size: 11px; color: #92929F;")

        status_text.addWidget(status_title)
        status_text.addWidget(self.status_label)
        status_layout.addLayout(status_text)
        status_layout.addStretch()

        self.status_indicator = QLabel("●")
        self.status_indicator.setStyleSheet("color: #A78BFA; font-size: 19px;")
        status_layout.addWidget(self.status_indicator)

        main_layout.addWidget(status_card)
        main_layout.addSpacing(27)

        # SETTINGS SECTION
        section_header = QHBoxLayout()
        settings_title = QLabel("EFECTOS VISUALES")
        settings_title.setStyleSheet("""
            color: #858594;
            font-size: 10px;
            font-weight: 700;
            letter-spacing: 1.2px;
        """)
        section_header.addWidget(settings_title)
        section_header.addStretch()

        auto_label = QLabel("APLICACIÓN AUTOMÁTICA")
        auto_label.setStyleSheet("""
            color: #777784;
            font-size: 9px;
            font-weight: 600;
            letter-spacing: 0.5px;
        """)
        section_header.addWidget(auto_label)
        main_layout.addLayout(section_header)
        main_layout.addSpacing(12)

        self.animations_card = self.create_setting_card(
            "Animaciones",
            "Controla las transiciones y animaciones de ventanas, menús y controles.",
            "Activadas",
            "✦",
        )
        main_layout.addWidget(self.animations_card)
        main_layout.addSpacing(12)

        self.transparency_card = self.create_setting_card(
            "Transparencias",
            "Controla los efectos de transparencia de ventanas y barra de tareas.",
            "Activadas",
            "◈",
        )
        main_layout.addWidget(self.transparency_card)

        main_layout.addStretch()
        main_layout.addSpacing(18)

        # BOTTOM ACTIONS
        bottom_line = QFrame()
        bottom_line.setFixedHeight(1)
        bottom_line.setStyleSheet("background-color: #292933; border: none;")
        main_layout.addWidget(bottom_line)
        main_layout.addSpacing(16)

        bottom = QHBoxLayout()
        bottom.setSpacing(12)

        self.restore_button = QPushButton("↺  Restaurar configuración")
        self.restore_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self.restore_button.setMinimumHeight(38)
        self.restore_button.setStyleSheet("""
            QPushButton {
                background-color: #20202A;
                color: #D4D4DC;
                border: 1px solid #353541;
                border-radius: 9px;
                padding: 8px 14px;
                font-size: 11px;
                font-weight: 600;
            }
            QPushButton:hover {
                background-color: #2A2935;
                border-color: #51416F;
                color: #FFFFFF;
            }
            QPushButton:pressed {
                background-color: #191921;
            }
        """)
        bottom.addWidget(self.restore_button)

        self.update_button = QPushButton("↻  Buscar actualizaciones")
        self.update_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self.update_button.setMinimumHeight(38)
        self.update_button.setStyleSheet("""
            QPushButton {
                background-color: #29213F;
                color: #D8CCFF;
                border: 1px solid #51416F;
                border-radius: 9px;
                padding: 8px 14px;
                font-size: 11px;
                font-weight: 600;
            }
            QPushButton:hover {
                background-color: #382B55;
                color: #FFFFFF;
            }
            QPushButton:disabled {
                color: #777784;
                background-color: #20202A;
                border-color: #353541;
            }
        """)
        bottom.addWidget(self.update_button)
        bottom.addStretch()

        footer = QLabel("WINDOWS OPTIMIZER  •  LIGHTWEIGHT SYSTEM UTILITY")
        footer.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        footer.setStyleSheet("""
            color: #666673;
            font-size: 9px;
            font-weight: 600;
            letter-spacing: 0.4px;
        """)
        bottom.addWidget(footer)
        main_layout.addLayout(bottom)

        # EVENTS: los cambios se aplican inmediatamente.
        self.animations_toggle.toggled.connect(self.on_toggle_changed)
        self.transparency_toggle.toggled.connect(self.on_toggle_changed)
        self.restore_button.clicked.connect(self.restore_settings)
        self.update_button.clicked.connect(self.check_for_updates)
        QTimer.singleShot(1800, lambda: self.check_for_updates(manual=False))

    def check_for_updates(self, manual=True):
        if hasattr(self, "update_check_worker") and self.update_check_worker.isRunning():
            return

        self.update_button.setEnabled(False)
        if manual:
            self.update_button.setText("Comprobando...")

        self.update_check_worker = UpdateCheckWorker(self)
        self.update_check_worker.update_available.connect(self.on_update_available)
        self.update_check_worker.up_to_date.connect(
            lambda: self.on_update_up_to_date(manual)
        )
        self.update_check_worker.failed.connect(
            lambda error: self.on_update_check_failed(error, manual)
        )
        self.update_check_worker.finished.connect(self.restore_update_button)
        self.update_check_worker.start()

    def restore_update_button(self):
        self.update_button.setEnabled(True)
        self.update_button.setText("↻  Buscar actualizaciones")

    def on_update_up_to_date(self, manual):
        if manual:
            QMessageBox.information(
                self,
                "Windows Optimizer",
                f"Ya tenés la última versión ({APP_VERSION}).",
            )

    def on_update_check_failed(self, error, manual):
        if manual:
            QMessageBox.warning(
                self,
                "No se pudo buscar actualizaciones",
                f"No fue posible consultar GitHub.\n\n{error}",
            )

    def on_update_available(self, release_info):
        notes = release_info.get("notes") or "No se publicaron detalles para esta versión."
        message = (
            f"Está disponible Windows Optimizer {release_info['version']}.\n"
            f"Tu versión actual: {APP_VERSION}.\n\n"
            f"Novedades:\n{notes[:2500]}\n\n"
            "¿Querés descargar e instalar la actualización ahora?"
        )
        answer = QMessageBox.question(
            self,
            "Nueva actualización disponible",
            message,
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.Yes,
        )
        if answer != QMessageBox.StandardButton.Yes:
            return

        self.update_button.setEnabled(False)
        self.update_button.setText("Descargando...")
        self.update_download_worker = UpdateDownloadWorker(release_info, self)
        self.update_download_worker.progress.connect(
            lambda value: self.update_button.setText(f"Descargando... {value}%")
        )
        self.update_download_worker.downloaded.connect(self.on_update_downloaded)
        self.update_download_worker.failed.connect(self.on_update_download_failed)
        self.update_download_worker.finished.connect(self.restore_update_button)
        self.update_download_worker.start()

    def on_update_downloaded(self, installer_path):
        answer = QMessageBox.question(
            self,
            "Descarga completada",
            "La actualización se descargó correctamente. "
            "Windows Optimizer se cerrará para iniciar el instalador.\n\n"
            "¿Continuar?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.Yes,
        )
        if answer != QMessageBox.StandardButton.Yes:
            return
        try:
            launch_installer(installer_path)
            from PySide6.QtWidgets import QApplication
            QApplication.quit()
        except Exception as error:
            QMessageBox.critical(
                self,
                "Error al iniciar la actualización",
                str(error),
            )

    def on_update_download_failed(self, error):
        QMessageBox.critical(
            self,
            "Error de descarga",
            f"No se pudo descargar la actualización.\n\n{error}",
        )

    def create_setting_card(self, title, description, checkbox_text, symbol):
        card = QFrame()
        card.setObjectName("settingCard")
        card.setMinimumHeight(126)
        card.setStyleSheet("""
            QFrame#settingCard {
                background-color: #1A1A22;
                border: 1px solid #2B2B36;
                border-radius: 13px;
            }
        """)

        layout = QHBoxLayout(card)
        layout.setContentsMargins(19, 17, 19, 17)
        layout.setSpacing(15)

        symbol_label = QLabel(symbol)
        symbol_label.setFixedSize(40, 40)
        symbol_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        symbol_label.setStyleSheet("""
            QLabel {
                color: #C4B5FD;
                background-color: #2B2140;
                border: 1px solid #40305F;
                border-radius: 11px;
                font-size: 19px;
                font-weight: 600;
            }
        """)
        layout.addWidget(symbol_label, alignment=Qt.AlignmentFlag.AlignTop)

        text_layout = QVBoxLayout()
        text_layout.setSpacing(6)

        name = QLabel(title)
        name.setStyleSheet("color: #F4F4F5; font-size: 14px; font-weight: 650;")

        desc = QLabel(description)
        desc.setWordWrap(True)
        desc.setMaximumWidth(390)
        desc.setStyleSheet("color: #92929F; font-size: 11px; line-height: 1.4;")

        text_layout.addWidget(name)
        text_layout.addWidget(desc)
        text_layout.addStretch()
        layout.addLayout(text_layout, 1)

        switch_layout = QVBoxLayout()
        switch_layout.setSpacing(7)
        switch_layout.setAlignment(Qt.AlignmentFlag.AlignCenter)

        toggle = ToggleSwitch()
        switch_layout.addWidget(toggle, alignment=Qt.AlignmentFlag.AlignCenter)

        label = QLabel("Activado" if toggle.isChecked() else "Desactivado")
        label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        label.setStyleSheet("color: #B8B8C3; font-size: 10px; font-weight: 600;")

        toggle.toggled.connect(
            lambda checked: label.setText(
                "Activado" if checked else "Desactivado"
            )
        )

        switch_layout.addWidget(label)
        layout.addLayout(switch_layout)

        if title == "Animaciones":
            self.animations_toggle = toggle
            self.animations_label = label

        elif title == "Transparencias":
            self.transparency_toggle = toggle
            self.transparency_label = label

        return card

    def load_settings(self):
        state = self.optimizer.get_state()

        # Evita aplicar cambios mientras se cargan los valores.
        self.animations_toggle.blockSignals(True)
        self.transparency_toggle.blockSignals(True)
        try:
            self.animations_toggle.setChecked(state["animations"])
            self.transparency_toggle.setChecked(state["transparency"])
        finally:
            self.animations_toggle.blockSignals(False)
            self.transparency_toggle.blockSignals(False)

        self.animations_label.setText(
            "Activado" if state["animations"] else "Desactivado"
        )

        self.transparency_label.setText(
            "Activado" if state["transparency"] else "Desactivado"
        )

        self.status_label.setText("Configuración detectada correctamente")
        self.status_indicator.setStyleSheet("color: #A78BFA; font-size: 19px;")

    
        
    def on_toggle_changed(self, _checked):

        toggle = self.sender()

        # Evitar cambios simultáneos.
        self.animations_toggle.setEnabled(False)
        self.transparency_toggle.setEnabled(False)

        # Mostrar carga únicamente en el toggle seleccionado.
        toggle.set_loading(True)

        # Obtener el label correspondiente.
        label = (
            self.animations_label
            if toggle == self.animations_toggle
            else self.transparency_label
        )

        # Actualizar texto de estado.
        label.setText(
            "Aplicando..." if toggle.isChecked()
            else "Desactivando..."
        )

        self.status_label.setText("Aplicando cambios...")
        self.status_indicator.setStyleSheet(
            "color: #F59E0B; font-size: 19px;"
        )

        # Ejecutar cambios en segundo plano.
        self.worker = ApplyWorker(
            self.optimizer,
            self.animations_toggle.isChecked(),
            self.transparency_toggle.isChecked()
        )

        self.worker.finished_successfully.connect(
            self.on_apply_success
        )

        self.worker.failed.connect(
            self.on_apply_error
        )

        self.worker.start()



    def on_apply_success(self, actual_state):

        # Detener indicador de carga.
        self.animations_toggle.set_loading(False)
        self.transparency_toggle.set_loading(False)

        # Actualizar textos.
        self.animations_label.setText(
            "Activado" if actual_state["animations"] else "Desactivado"
        )

        self.transparency_label.setText(
            "Activado" if actual_state["transparency"] else "Desactivado"
        )

        # Habilitar interruptores.
        self.animations_toggle.setEnabled(True)
        self.transparency_toggle.setEnabled(True)

        self.status_label.setText("Cambios aplicados correctamente")
        self.status_indicator.setStyleSheet(
            "color: #22C55E; font-size: 19px;"
        )


    def on_apply_error(self, error):

        self.animations_toggle.set_loading(False)
        self.transparency_toggle.set_loading(False)

        self.animations_toggle.setEnabled(True)
        self.transparency_toggle.setEnabled(True)

        self.load_settings()

        self.status_label.setText("Error al aplicar cambios")
        self.status_indicator.setStyleSheet(
            "color: #EF4444; font-size: 19px;"
        )

        QMessageBox.critical(
            self,
            "Error",
            f"No se pudieron aplicar los cambios:\n\n{error}"
        )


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
            self.status_indicator.setStyleSheet("color: #22C55E; font-size: 19px;")

            if show_message:
                QMessageBox.information(
                    self,
                    "Windows Optimizer",
                    "Los cambios se aplicaron correctamente.",
                )

        except Exception as error:
            self.status_label.setText("Error al aplicar cambios")
            self.status_indicator.setStyleSheet("color: #EF4444; font-size: 19px;")
            self.load_settings()
            QMessageBox.critical(
                self,
                "Error",
                f"No se pudieron aplicar los cambios:\n\n{error}",
            )

    def restore_settings(self):
        try:
            self.optimizer.restore()
            self.load_settings()

            self.status_label.setText("Configuración original restaurada")
            self.status_indicator.setStyleSheet("color: #22C55E; font-size: 19px;")

            QMessageBox.information(
                self,
                "Windows Optimizer",
                "La configuración original fue restaurada.",
            )

        except FileNotFoundError:
            QMessageBox.warning(
                self,
                "Windows Optimizer",
                "No hay una copia de seguridad disponible.",
            )

        except Exception as error:
            QMessageBox.critical(
                self,
                "Error",
                f"No se pudo restaurar la configuración:\n\n{error}",
            )
            self.load_settings()
