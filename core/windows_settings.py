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
    """Read and modify Windows user-interface visual settings."""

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

    # Animation-related bits mirrored in UserPreferencesMask.
    # Actual live settings are applied through SystemParametersInfoW below.
    # Only these bits are changed; all other user preferences are preserved.
    ANIMATION_MASK_BITS = {
        0: 0x0E,
        1: 0x0C,
        4: 0x02,
    }

    SPI_SETANIMATION = 0x0049

    SPI_GETMENUANIMATION = 0x1002
    SPI_SETMENUANIMATION = 0x1003
    SPI_GETCOMBOBOXANIMATION = 0x1004
    SPI_SETCOMBOBOXANIMATION = 0x1005
    SPI_GETLISTBOXSMOOTHSCROLLING = 0x1006
    SPI_SETLISTBOXSMOOTHSCROLLING = 0x1007
    SPI_GETSELECTIONFADE = 0x1014
    SPI_SETSELECTIONFADE = 0x1015
    SPI_GETTOOLTIPANIMATION = 0x1016
    SPI_SETTOOLTIPANIMATION = 0x1017
    SPI_GETCLIENTAREAANIMATION = 0x1042
    SPI_SETCLIENTAREAANIMATION = 0x1043

    SPIF_UPDATEINIFILE = 0x01
    SPIF_SENDCHANGE = 0x02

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
        """Read the Windows 11 Animation effects switch from the registry."""
        data = self._read_user_preferences_mask()
        return bool(data[4] & 0x02)

    def _set_system_parameter_bool(self, action, enabled):
        """Apply a BOOL system parameter and persist it in the user profile."""
        value = wintypes.BOOL(bool(enabled))
        result = self.user32.SystemParametersInfoW(
            action,
            0,
            ctypes.byref(value),
            self.SPIF_UPDATEINIFILE | self.SPIF_SENDCHANGE,
        )
        if not result:
            raise ctypes.WinError(ctypes.get_last_error())

    def _get_system_parameter_bool(self, action):
        """Read a BOOL system parameter from Windows."""
        value = wintypes.BOOL()
        result = self.user32.SystemParametersInfoW(
            action,
            0,
            ctypes.byref(value),
            0,
        )
        if not result:
            raise ctypes.WinError(ctypes.get_last_error())
        return bool(value.value)

    def set_accessibility_animations(self, enabled):
        """Set all six animation-related visual effects and verify each one."""
        enabled = bool(enabled)

        # These are the individual Windows controls for the six options
        # following TaskbarAnimations and MinAnimate in Performance Options.
        animation_settings = (
            ("animaciones del área de cliente", self.SPI_SETCLIENTAREAANIMATION,
             self.SPI_GETCLIENTAREAANIMATION),
            ("animación de menús", self.SPI_SETMENUANIMATION,
             self.SPI_GETMENUANIMATION),
            ("atenuación de selección", self.SPI_SETSELECTIONFADE,
             self.SPI_GETSELECTIONFADE),
            ("animación de información sobre herramientas",
             self.SPI_SETTOOLTIPANIMATION, self.SPI_GETTOOLTIPANIMATION),
            ("animación de cuadros combinados", self.SPI_SETCOMBOBOXANIMATION,
             self.SPI_GETCOMBOBOXANIMATION),
            ("desplazamiento suave de cuadros de lista",
             self.SPI_SETLISTBOXSMOOTHSCROLLING,
             self.SPI_GETLISTBOXSMOOTHSCROLLING),
        )

        # Apply the settings here; set_animations() calls this method again
        # after all WM_SETTINGCHANGE notifications to prevent those broadcasts
        # from restoring stale values.
        for _, set_action, _ in animation_settings:
            self._set_system_parameter_bool(set_action, enabled)

        # Keep the corresponding registry bits synchronized while preserving
        # every unrelated preference.
        data = bytearray(self._read_user_preferences_mask())
        for byte_index, bit_mask in self.ANIMATION_MASK_BITS.items():
            if enabled:
                data[byte_index] |= bit_mask
            else:
                data[byte_index] &= ~bit_mask

        self.write_value(
            self.ACCESSIBILITY_DESKTOP_KEY,
            self.USER_PREFERENCES_MASK,
            bytes(data),
            winreg.REG_BINARY,
        )

        # Verify the actual Win32 settings, not only the registry mask.
        failed = []
        for label, _, get_action in animation_settings:
            actual = self._get_system_parameter_bool(get_action)
            if actual != enabled:
                failed.append(label)

        if failed:
            state = "activar" if enabled else "desactivar"
            raise RuntimeError(
                f"Windows no permitió {state}: " + ", ".join(failed)
            )

        actual_mask_state = self.get_accessibility_animations()
        if actual_mask_state != enabled:
            current = self._read_user_preferences_mask().hex(" ")
            raise RuntimeError(
                "Windows no guardó UserPreferencesMask como se esperaba. "
                f"Valor actual: {current}"
            )

    def set_minimize_animations(self, enabled):
        """Set the separate minimize/restore window animation setting."""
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

        # Keep Windows in Custom mode so individual visual effects are honored.
        self.write_value(
            self.VISUAL_EFFECTS_KEY,
            "VisualFXSetting",
            3,
            winreg.REG_DWORD,
        )

        # The two independent settings that already work.
        self.set_minimize_animations(enabled)
        self.write_value(
            self.EXPLORER_KEY,
            "TaskbarAnimations",
            int(enabled),
            winreg.REG_DWORD,
        )

        # Notify Windows about registry changes first.
        self.notify_windows(self.ACCESSIBILITY_DESKTOP_KEY)
        self.notify_windows("WindowMetrics")
        self.notify_windows(self.VISUAL_EFFECTS_KEY)

        # IMPORTANT: apply the other six switches AFTER notifications.
        # WM_SETTINGCHANGE can reload stale values and undo earlier SPI calls.
        self.set_accessibility_animations(enabled)

        # Report the state actually read back from the registry.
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
