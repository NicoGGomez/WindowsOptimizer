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
    # Windows 11 Accessibility > Visual effects > Animation effects
    ACCESSIBILITY_DESKTOP_KEY = r"Control Panel\Desktop"
    USER_PREFERENCES_MASK = "UserPreferencesMask"

    # Other, narrower animation settings.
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

    # These bits changed on this machine when the Windows 11
    # Animation effects switch was toggled manually.
    ANIMATION_MASKS = {
        0: 0x0E,
        1: 0x0C,
        4: 0x02,
    }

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
        return bytearray(value)

    def get_accessibility_animations(self):
        data = self._read_user_preferences_mask()
        # On Windows 11, the Accessibility > Animation effects switch is
        # represented by "Animate controls and elements inside windows".
        # Its state is the 0x02 bit in byte 5 (index 4). The other mask bits
        # represent the other animation rows grouped by that switch.
        return bool(data[4] & 0x02)

    def set_accessibility_animations(self, enabled):
        enabled = bool(enabled)

        # Individual visual-effect flags are only honored in Custom mode.
        # 3 = Custom (0 = let Windows choose, 1 = best appearance,
        # 2 = best performance, 3 = custom).
        self.write_value(
            self.VISUAL_EFFECTS_KEY,
            "VisualFXSetting",
            3,
            winreg.REG_DWORD,
        )

        data = self._read_user_preferences_mask()

        # These bits changed together when this PC's Windows 11
        # Animation effects switch was toggled manually. Preserve all
        # unrelated preference bits.
        for index, mask in self.ANIMATION_MASKS.items():
            if enabled:
                data[index] |= mask
            else:
                data[index] &= (~mask) & 0xFF

        self.write_value(
            self.ACCESSIBILITY_DESKTOP_KEY,
            self.USER_PREFERENCES_MASK,
            bytes(data),
            winreg.REG_BINARY,
        )

        # Minimize/maximize animation is a separate member of the same
        # Windows animation group.
        self.write_value(
            self.DESKTOP_KEY,
            "MinAnimate",
            "1" if enabled else "0",
            winreg.REG_SZ,
        )

        # The switch state is represented by byte 5 / bit 0x02.
        actual = self.get_accessibility_animations()
        if actual != enabled:
            raise RuntimeError(
                "No se pudo actualizar UserPreferencesMask."
            )

        # Notify Windows that both the desktop preference and the visual
        # effects mode changed. Settings may need to be reopened to refresh.
        self.notify_windows(self.ACCESSIBILITY_DESKTOP_KEY)
        self.notify_windows(self.VISUAL_EFFECTS_KEY)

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
        user32 = ctypes.WinDLL("user32", use_last_error=True)
        user32.SendMessageTimeoutW.argtypes = [
            wintypes.HWND,
            wintypes.UINT,
            wintypes.WPARAM,
            wintypes.LPARAM,
            wintypes.UINT,
            wintypes.UINT,
            ctypes.POINTER(ctypes.c_size_t),
        ]
        user32.SendMessageTimeoutW.restype = ctypes.c_size_t

        message = ctypes.create_unicode_buffer(setting)
        result_value = ctypes.c_size_t()
        response = user32.SendMessageTimeoutW(
            wintypes.HWND(0xFFFF),  # HWND_BROADCAST
            0x001A,                 # WM_SETTINGCHANGE
            0,
            ctypes.addressof(message),
            0x0002,                 # SMTO_ABORTIFHUNG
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

        # This is the setting that controls the Windows 11 Accessibility switch.
        self.set_accessibility_animations(enabled)

        # Keep the narrower minimize/maximize and taskbar settings in sync.
        user32 = ctypes.WinDLL("user32", use_last_error=True)
        user32.SystemParametersInfoW.argtypes = [
            wintypes.UINT,
            wintypes.UINT,
            ctypes.c_void_p,
            wintypes.UINT,
        ]
        user32.SystemParametersInfoW.restype = wintypes.BOOL

        animation_info = ANIMATIONINFO()
        animation_info.cbSize = ctypes.sizeof(ANIMATIONINFO)
        animation_info.iMinAnimate = int(enabled)
        result = user32.SystemParametersInfoW(
            0x0049,  # SPI_SETANIMATION
            animation_info.cbSize,
            ctypes.byref(animation_info),
            0x03,    # SPIF_UPDATEINIFILE | SPIF_SENDCHANGE
        )
        if not result:
            raise ctypes.WinError(ctypes.get_last_error())

        self.write_value(
            self.DESKTOP_KEY,
            "MinAnimate",
            "1" if enabled else "0",
            winreg.REG_SZ,
        )
        self.write_value(
            self.EXPLORER_KEY,
            "TaskbarAnimations",
            int(enabled),
            winreg.REG_DWORD,
        )

        self.notify_windows("WindowMetrics")
        print(f"Animaciones: {'activadas' if enabled else 'desactivadas'}")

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
        print(f"Transparencias: {'activadas' if enabled else 'desactivadas'}")
