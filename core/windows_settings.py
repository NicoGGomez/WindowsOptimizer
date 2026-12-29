import subprocess
import winreg
import ctypes

from ctypes import wintypes

class ANIMATIONINFO(ctypes.Structure):
    _fields_ = [
        ("cbSize", wintypes.UINT),
        ("iMinAnimate", ctypes.c_int),
    ]

class WindowsSettings:
    """Obtiene y modifica la configuracion de interfaz visual del usuario."""

    ACCESSIBILITY_DESKTOP_KEY = r"Control Panel\Desktop"
    USER_PREFERENCES_MASK = "UserPreferencesMask"

    DESKTOP_KEY = r"Control Panel\Desktop\WindowMetrics"
    EXPLORER_KEY = (
        r"Software\Microsoft\Windows\CurrentVersion"
        r"\Explorer\Advanced"
    )

    PERSONALIZE_KEY = (
        r"Software\Microsoft\Windows\CurrentVersion"
        r"\Themes\Personalize"
    )

    VISUAL_EFFECTS_KEY = (
        r"Software\Microsoft\Windows\CurrentVersion"
        r"\Explorer\VisualEffects"
    )

    SPI_SETANIMATION = 0x0049 # Configura animación de ventanas.

    SPI_GETMENUANIMATION = 0x1002 # Consulta animación de menús.
    SPI_SETMENUANIMATION = 0x1003 # Activa/desactiva animación de menús.
    SPI_GETCOMBOBOXANIMATION = 0x1004 # Consulta animación de ComboBox.
    SPI_SETCOMBOBOXANIMATION = 0x1005 # Modifica animación de ComboBox.
    SPI_GETLISTBOXSMOOTHSCROLLING = 0x1006 # Consulta desplazamiento suave.
    SPI_SETLISTBOXSMOOTHSCROLLING = 0x1007 # Modifica desplazamiento suave.
    SPI_GETSELECTIONFADE = 0x1014 # Consulta efecto de desvanecimiento.
    SPI_SETSELECTIONFADE = 0x1015 # Modifica efecto de desvanecimiento.
    SPI_GETTOOLTIPANIMATION = 0x1016 # Consulta animación de Tooltips.
    SPI_SETTOOLTIPANIMATION = 0x1017 # Modifica animación de Tooltips.
    SPI_GETCLIENTAREAANIMATION = 0x1042 # Consulta animaciones del área cliente.
    SPI_SETCLIENTAREAANIMATION = 0x1043 # Modifica animaciones del área cliente.

    SPIF_UPDATEINIFILE = 0x01 # solicita guardar el cambio en la configuración del usuario.
    SPIF_SENDCHANGE = 0x02 # notifica a las aplicaciones que hubo un cambio.

    def __init__(self):
        self.user32 = ctypes.WinDLL("user32", use_last_error=True)
        self.user32.SystemParametersInfoW.argtypes = [
            wintypes.UINT,
            wintypes.UINT,
            ctypes.c_void_p,
            wintypes.UINT,
        ]
        self.user32.SystemParametersInfoW.restype = wintypes.BOOL

    def read_value(self, key_path, value_name, default):
        try:
            with winreg.OpenKey(
                winreg.HKEY_CURRENT_USER,
                key_path,
                0,
                winreg.KEY_READ,
            ) as key:
                value, _ = winreg.QueryValueEx(key, value_name)
                return value
        except FileNotFoundError:
            return default

    def write_value(self, key_path, value_name, value, value_type):
        with winreg.CreateKey(
            winreg.HKEY_CURRENT_USER,
            key_path,
        ) as key:
            winreg.SetValueEx(key, value_name, 0, value_type, value)

    def _read_user_preferences_mask(self):
        value = self.read_value(
            self.ACCESSIBILITY_DESKTOP_KEY,
            self.USER_PREFERENCES_MASK,
            None,
        )
        if not isinstance(value, (bytes, bytearray)) or len(value) < 8:
            raise RuntimeError(
                "No se encontró un UserPreferencesMask binario válido "
                "en HKCU\\Control Panel\\Desktop."
            )
        return bytes(value)

    def get_accessibility_animations(self):
        """Obtiene la configuracion de efectos visuales del registro de Windows 11"""
        data = self._read_user_preferences_mask()
        return bool(data[4] & 0x02)

    def _set_pvparam_boolean(self, action, enabled):
        """Envía el valor booleano directamente en pvParam (1 o 0)."""
        result = self.user32.SystemParametersInfoW(
            action,
            0,
            ctypes.c_void_p(1 if enabled else 0),
            self.SPIF_UPDATEINIFILE | self.SPIF_SENDCHANGE,
        )

        if not result:
            raise ctypes.WinError(ctypes.get_last_error())

    def set_accessibility_animations(self, enabled):
        """Activa o desactiva seis efectos de animación mediante APIs nativas de Win32."""
        enabled = bool(enabled)

        # These SPI_SET actions expect pvParam = (PVOID)TRUE/FALSE.
        # Passing ctypes.byref(BOOL(...)) is incorrect for these actions.
        animation_actions = (
            self.SPI_SETCLIENTAREAANIMATION,       # Animate controls/elements
            self.SPI_SETMENUANIMATION,             # Fade/slide menus
            self.SPI_SETSELECTIONFADE,             # Fade menu items after click
            self.SPI_SETTOOLTIPANIMATION,          # Fade/slide tooltips
            self.SPI_SETCOMBOBOXANIMATION,         # Slide open combo boxes
            self.SPI_SETLISTBOXSMOOTHSCROLLING,    # Smooth-scroll list boxes
        )

        for action in animation_actions:
            self._set_pvparam_boolean(action, enabled)

    def set_minimize_animations(self, enabled):
        """Activa o desactiva la animación de minimizar y restaurar ventanas."""
        animation_info = ANIMATIONINFO()
        animation_info.cbSize = ctypes.sizeof(ANIMATIONINFO)
        animation_info.iMinAnimate = int(bool(enabled))

        result = self.user32.SystemParametersInfoW(
            self.SPI_SETANIMATION,
            animation_info.cbSize,
            ctypes.byref(animation_info),
            self.SPIF_UPDATEINIFILE | self.SPIF_SENDCHANGE,
        )
        if not result:
            raise ctypes.WinError(ctypes.get_last_error())

        self.write_value(
            self.DESKTOP_KEY,
            "MinAnimate",
            "1" if enabled else "0",
            winreg.REG_SZ,
        )

    def get_state(self):
        animations = self.get_accessibility_animations()
        transparency = bool(
            self.read_value(
                self.PERSONALIZE_KEY,
                "EnableTransparency",
                1,
            )
        )
        return {
            "animations": animations,
            "transparency": transparency,
        }

    def notify_windows(self, setting):
        self.user32.SendMessageTimeoutW.argtypes = [
            wintypes.HWND,
            wintypes.UINT,
            wintypes.WPARAM,
            wintypes.LPARAM,
            wintypes.UINT,
            wintypes.UINT,
            ctypes.POINTER(ctypes.c_size_t),
        ]
        self.user32.SendMessageTimeoutW.restype = ctypes.c_size_t

        message = ctypes.create_unicode_buffer(setting)
        result_value = ctypes.c_size_t()
        response = self.user32.SendMessageTimeoutW(
            wintypes.HWND(0xFFFF),
            0x001A,  # WM_SETTINGCHANGE
            0,
            ctypes.addressof(message),
            0x0002,  # SMTO_ABORTIFHUNG
            1000,
            ctypes.byref(result_value),
        )
        if not response:
            error = ctypes.get_last_error()
            if error:
                raise ctypes.WinError(error)
            raise RuntimeError("Windows no recibió WM_SETTINGCHANGE.")

    def set_animations(self, enabled):
        enabled = bool(enabled)

        # Custom mode allows Windows to honor individual visual-effect values.
        self.write_value(
            self.VISUAL_EFFECTS_KEY,
            "VisualFXSetting",
            3,
            winreg.REG_DWORD,
        )

        # First two options: taskbar and minimize/maximize animations.
        self.set_minimize_animations(enabled)
        self.write_value(
            self.EXPLORER_KEY,
            "TaskbarAnimations",
            int(enabled),
            winreg.REG_DWORD,
        )

        # Remaining six options: use the correct SystemParametersInfo pvParam.
        self.set_accessibility_animations(enabled)

        # Broadcast once after all requested settings have been applied.
        self.notify_windows("VisualEffects")

        actual = self.get_accessibility_animations()
        print(
            f"Animaciones solicitadas: "
            f"{'activadas' if enabled else 'desactivadas'} | "
            f"Estado del registro: "
            f"{'activadas' if actual else 'desactivadas'} | "
            f"Máscara: {self._read_user_preferences_mask().hex(' ')}"
        )

    def set_transparency(self, enabled):
        value = 1 if enabled else 0
        command = (
            "Set-ItemProperty "
            "-Path 'HKCU:\\Software\\Microsoft\\Windows\\CurrentVersion\\Themes\\Personalize' "
            f"-Name EnableTransparency -Value {value}"
        )
        subprocess.run(
            ["powershell", "-NoProfile", "-Command", command],
            check=True,
            capture_output=True,
            text=True,
        )
        self.notify_windows("ImmersiveColorSet")
        print(
            f"Transparencias: "
            f"{'activadas' if enabled else 'desactivadas'}"
        )
