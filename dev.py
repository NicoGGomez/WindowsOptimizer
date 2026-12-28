
import sys
import time
import subprocess
from pathlib import Path
from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler

BASE_DIR = Path(__file__).resolve().parent
APP = BASE_DIR / "main.py"

process = None
last_change = 0


def iniciar_app():
    global process

    print("\n🚀 Iniciando Windows Optimizer...")
    process = subprocess.Popen(
        [sys.executable, str(APP)],
        cwd=str(BASE_DIR)
    )


def reiniciar_app():
    global process

    if process and process.poll() is None:
        print("🔄 Reiniciando aplicación...")
        process.terminate()

        try:
            process.wait(timeout=3)
        except subprocess.TimeoutExpired:
            process.kill()
            process.wait()

    iniciar_app()


class CambiosHandler(FileSystemEventHandler):

    def on_any_event(self, event):
        global last_change

        if event.is_directory:
            return

        path = Path(event.src_path)

        if path.suffix != ".py":
            return

        if any(part in {".venv", "__pycache__", "build", "dist"}
               for part in path.parts):
            return

        last_change = time.time()
        print(f"📝 Cambio detectado: {path.name}")


if __name__ == "__main__":

    observer = Observer()
    observer.schedule(
        CambiosHandler(),
        str(BASE_DIR),
        recursive=True
    )

    iniciar_app()
    observer.start()

    print("👀 Esperando cambios en archivos Python...")

    try:
        while True:
            time.sleep(0.3)

            if last_change and time.time() - last_change > 1.2:
                last_change = 0
                reiniciar_app()

    except KeyboardInterrupt:
        observer.stop()

        if process and process.poll() is None:
            process.terminate()

    observer.join()
