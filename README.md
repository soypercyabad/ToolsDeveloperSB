# 💻 ToolsDeveloperSB Info

## Descripción

Este proyecto, creado en Python, ofrece a los desarrolladores un conjunto de herramientas diseñadas para agilizar y simplificar la búsqueda y consulta de datos en bases de datos SQL. Su objetivo principal es automatizar y optimizar tareas recurrentes relacionadas con la extracción de información en SQL, lo que mejora la productividad en las actividades cotidianas de los equipos de desarrollo.

## Visuales

<img src="https://github.com/soypercyabad/ToolsDeveloperSB/blob/master/imgproject/ToolsDeveloperSB.png" alt="ToolsDeveloperSB">

## Empezando 🚀

Estas instrucciones te guiarán para obtener una copia de este proyecto en funcionamiento en tu máquina local para propósitos de desarrollo y pruebas.

### Prerrequisitos 📋

> [!NOTE]
> Para poder ejecutar este proyecto en Python, asegúrate de tener una versión de Python 3.x instalada. Puedes descargarla desde [Python.org](https://www.python.org/).

- [Bibliotecas necesarias]

### Entorno de desarrollo 💻

> [!IMPORTANT]
> **Estos comandos se deben ejecutar en la consola de bash**

- Crear un entorno virtual Python:

```bash
python -m venv .venv
```

- Activar el entorno virtual:

```bash
source .venv/Scripts/activate
```

- Instalar las dependencias principales y de desarrollo:

```bash
pip install -r requirements.txt
pip install -r requirements-dev.txt
```

- Copiar el fichero .env.example a .env y completar los valores de las variables de entorno:

```bash
cp .env.example .env
```

- Levantar proyecto

```bash
python src/monitor.py
```

- Actualizar fichero requirements.txt (Ojo: `pip freeze` incluirá dependencias de desarrollo, revisar manualmente que no se cuele `watchdog` en el archivo final de producción):

```bash
pip freeze > requirements.txt
```

### Clonacion del repo 🔧

Una guía paso a paso sobre cómo clonar repositorio para el entorno de desarrollo.

```bash
git clone https://github.com/soypercyabad/ToolsDeveloperSB.git
```

## Compilar un ejecutable ⚙️

Instrucciones para compilar un ejecutable incluyendo el icono del proyecto:

```bash
pyinstaller --onefile --windowed --add-data ".env;." --add-data "images;images" --add-data "version.txt;." --add-data "CHANGELOG.md;." --icon=fursona.ico --name=ToolsDeveloperSB src/app.py
```

## Release

Puedes descargar el ejecutable del la ultima version del release [aquí](https://github.com/soypercyabad/ToolsDeveloperSB/releases/).

## Uso del ejecutable

> [!NOTE]
> Para poder hacer uso del proyecto es `Obligatorio el uso de la Vpn`

## Contribuciones 📦

Para proponer mejoras, crea una rama a partir de `master` y envía un Pull Request. Ten en cuenta que, como mantenedor principal, soy el único que revisa/aprueba los cambios y genera las nuevas versiones del proyecto.

## Soporte

Si tienes algún problema o sugerencia, por favor abre un problema [aquí](https://github.com/soypercyabad/ToolsDeveloperSB/issues).

## Autores ✒️

- **Percy Abad** - _Trabajo inicial_ - [Percy Abad](https://github.com/soypercyabad)
