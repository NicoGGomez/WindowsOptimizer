# Windows Optimizer

Una aplicación de escritorio ligera para Windows, diseñada para optimizar la experiencia del sistema mediante la administración de efectos visuales.

![Windows](https://img.shields.io/badge/Plataforma-Windows-0078D4?logo=windows&logoColor=white)
![Python](https://img.shields.io/badge/Python-3.12%2B-3776AB?logo=python&logoColor=white)
![PySide6](https://img.shields.io/badge/Interfaz-PySide6-41CD52)
![Versión](https://img.shields.io/badge/Versión-1.0-8B5CF6)

## Descripción

Windows Optimizer permite administrar de manera sencilla los efectos visuales de Windows desde una interfaz moderna, minimalista y fácil de utilizar.

Su objetivo es ofrecer mayor control sobre las animaciones y transparencias del sistema, permitiendo personalizar la experiencia visual y reducir efectos innecesarios.

Los cambios se aplican automáticamente al modificar cada interruptor, sin necesidad de presionar un botón adicional.

## Características

- **Animaciones:** permite activar o desactivar las animaciones y transiciones visuales de Windows.
- **Transparencias:** permite activar o desactivar los efectos de transparencia de ventanas y barra de tareas.
- **Aplicación automática:** los cambios se aplican inmediatamente al modificar las opciones.
- **Restauración de configuración:** permite recuperar la configuración original mediante una copia de seguridad.
- **Interfaz moderna:** diseño oscuro con detalles en violeta.
- **Instalador:** permite instalar la aplicación y crear un acceso directo en el escritorio.

## Descarga

Podés descargar la última versión desde la sección de Releases:

### [Descargar Windows Optimizer](https://github.com/NicoGGomez/WindowsOptimizer/releases/latest)

1. Ingresá a la última versión publicada.
2. Descargá `WindowsOptimizer_Setup.exe`.
3. Ejecutá el instalador.
4. Seguí los pasos de instalación.
5. Abrí Windows Optimizer desde el escritorio.

## Capturas de pantalla

<!-- Agregar capturas de la aplicación -->

## Instalación desde el código fuente

### Requisitos

- Windows 10 o Windows 11.
- Python 3.12 o superior.

### Configuración

Cloná el repositorio:

```bash
git clone https://github.com/NicoGGomez/WindowsOptimizer.git
cd WindowsOptimizer
```

Creá un entorno virtual:

```bash
python -m venv .venv
```

Activá el entorno virtual:

```bash
.venv\Scripts\activate
```

Instalá las dependencias:

```bash
pip install -r requirements.txt
```

Ejecutá la aplicación:

```bash
python main.py
```

## Generar el ejecutable

Para generar una versión independiente de Python, ejecutá:

```bash
build.bat
```

El ejecutable se generará en:

```text
dist/WindowsOptimizer/
```

El instalador se puede generar utilizando el script de Inno Setup ubicado en:

```text
installer/windowsOptimizer.iss
```

## Estructura del proyecto

```text
WindowsOptimizer/
│
├── assets/
│   └── windowsOptimizer.ico
│
├── core/
│
├── installer/
│   └── windowsOptimizer.iss
│
├── ui/
│   └── main_window.py
│
├── main.py
├── build.bat
├── requirements.txt
└── README.md
```

## Tecnologías utilizadas

- **Python:** lenguaje principal.
- **PySide6:** desarrollo de la interfaz gráfica.
- **Windows Registry:** administración de configuraciones del sistema.
- **Windows System Parameters API:** control de efectos visuales.
- **PyInstaller:** generación del ejecutable.
- **Inno Setup:** creación del instalador.

## Aviso

Windows Optimizer modifica configuraciones relacionadas con los efectos visuales de Windows.

Se recomienda utilizar la opción de restauración cuando se quiera recuperar la configuración original, siempre que exista una copia de seguridad disponible.

## Autor

Desarrollado por **NicoGGomez**.

- GitHub: [@NicoGGomez](https://github.com/NicoGGomez)

---

**Windows Optimizer**  
*Una herramienta ligera para personalizar y optimizar la experiencia visual de Windows.*