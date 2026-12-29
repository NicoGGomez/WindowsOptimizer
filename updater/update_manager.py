\
import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile
import urllib.error
import urllib.request
from pathlib import Path

from PySide6.QtCore import QThread, Signal

from version import APP_VERSION, GITHUB_REPO


API_URL = (
    "https://api.github.com/repos/"
    f"{GITHUB_REPO}/releases/latest"
)
USER_AGENT = "WindowsOptimizer-Updater"


def _version_tuple(value):
    """Convierte etiquetas como v62.3 en una tupla comparable."""
    match = re.search(r"(\d+)\.(\d+)\.(\d+)", str(value))
    if not match:
        raise ValueError(f"Formato de versión no válido: {value}")
    return tuple(int(part) for part in match.groups())


class UpdateCheckWorker(QThread):
    update_available = Signal(dict)
    up_to_date = Signal()
    failed = Signal(str)

    def run(self):
        try:
            request = urllib.request.Request(
                API_URL,
                headers={
                    "Accept": "application/vnd.github+json",
                    "User-Agent": USER_AGENT,
                },
            )
            with urllib.request.urlopen(request, timeout=12) as response:
                release = json.loads(response.read().decode("utf-8"))

            remote_version = release.get("tag_name", "").strip()
            if not remote_version:
                raise RuntimeError("La Release no contiene una etiqueta de versión.")

            if _version_tuple(remote_version) <= _version_tuple(APP_VERSION):
                self.up_to_date.emit()
                print("no hay version nueva")
                return

            print("hay version nueva")

            assets = release.get("assets", [])
            expected_name = f"WindowsOptimizer_Setup_{remote_version.lstrip('vV')}.exe"
            installer = next(
                (asset for asset in assets if asset.get("name") == expected_name),
                None,
            )

            # Compatibilidad con Releases cuyo instalador tenga otro nombre.
            if installer is None:
                candidates = [
                    asset for asset in assets
                    if asset.get("name", "").lower().endswith(".exe")
                    and "setup" in asset.get("name", "").lower()
                ]
                if len(candidates) == 1:
                    installer = candidates[0]

            if installer is None:
                raise RuntimeError(
                    "Hay una versión nueva, pero no encontré un instalador "
                    "WindowsOptimizer_Setup_*.exe en los archivos de la Release."
                )

            download_url = installer.get("browser_download_url", "")
            if not download_url.startswith("https://github.com/"):
                raise RuntimeError("La URL del instalador no es válida.")

            self.update_available.emit({
                "version": remote_version.lstrip("vV"),
                "name": installer["name"],
                "url": download_url,
                "size": installer.get("size", 0),
                "digest": installer.get("digest"),
                "notes": release.get("body", "").strip(),
                "html_url": release.get("html_url", ""),
            })

        except Exception as error:
            self.failed.emit(str(error))


class UpdateDownloadWorker(QThread):
    progress = Signal(int)
    downloaded = Signal(str)
    failed = Signal(str)

    def __init__(self, release_info, parent=None):
        super().__init__(parent)
        self.release_info = release_info

    def run(self):
        destination = None
        try:
            request = urllib.request.Request(
                self.release_info["url"],
                headers={"User-Agent": USER_AGENT},
            )
            with urllib.request.urlopen(request, timeout=30) as response:
                total = int(response.headers.get("Content-Length", "0"))
                fd, destination = tempfile.mkstemp(
                    prefix="WindowsOptimizer_Update_",
                    suffix=".exe",
                )
                os.close(fd)

                digest = hashlib.sha256()
                received = 0
                with open(destination, "wb") as output:
                    while True:
                        chunk = response.read(1024 * 256)
                        if not chunk:
                            break
                        output.write(chunk)
                        digest.update(chunk)
                        received += len(chunk)
                        if total:
                            self.progress.emit(min(100, int(received * 100 / total)))

            if received == 0:
                raise RuntimeError("El instalador descargado está vacío.")

            expected_digest = self.release_info.get("digest")
            if expected_digest and expected_digest.startswith("sha256:"):
                expected = expected_digest.split(":", 1)[1].lower()
                if digest.hexdigest().lower() != expected:
                    raise RuntimeError(
                        "La verificación SHA-256 falló. No se ejecutará el instalador."
                    )

            self.downloaded.emit(destination)

        except Exception as error:
            if destination and os.path.exists(destination):
                try:
                    os.remove(destination)
                except OSError:
                    pass
            self.failed.emit(str(error))


def launch_installer(installer_path):
    """Inicia el instalador y cierra la aplicación para liberar sus archivos."""
    installer_path = str(Path(installer_path).resolve())
    if not os.path.isfile(installer_path):
        raise FileNotFoundError("No se encuentra el instalador descargado.")

    subprocess.Popen([installer_path], close_fds=True)
