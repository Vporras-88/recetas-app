



# recetas-app

Aplicación de recetas de cocina en Python, con interfaz de línea de comandos (CLI),
persistencia en SQLite y arquitectura **MVC** (Modelo-Vista-Controlador) en carpetas
separadas. Gestionada con [uv](https://docs.astral.sh/uv/) como gestor de dependencias
y entorno.

## Funcionalidades

- Crear, listar, ver, editar y eliminar recetas (con ingredientes y pasos).
- Marcar/desmarcar recetas como favoritas.
- Gestionar categorías (crear y listar).
- Buscar recetas por nombre o por ingrediente.
- Filtrar recetas por categoría y/o dificultad.

## Estructura del proyecto (MVC)

```
src/recetas_app/
├── main.py            # Punto de entrada
├── database/           # Conexión SQLite, esquema y datos de ejemplo
├── models/             # Modelo: dataclasses + repositorios (acceso a datos, SQL)
├── views/               # Vista: impresión por consola y captura de input
└── controllers/         # Controlador: conecta vista y modelo, define el flujo
tests/                   # Tests con pytest (BD SQLite en memoria)
```

## Requisitos

- [uv](https://docs.astral.sh/uv/getting-started/installation/) instalado.
- Python 3.12 (uv lo gestiona automáticamente si no lo tienes).

## Uso

Instalar dependencias (crea el entorno virtual `.venv` automáticamente):

```bash
uv sync
```

Ejecutar la aplicación:

```bash
uv run recetas-app
```

La primera vez que se ejecuta, se crea el archivo `recetas.db` (SQLite) en la raíz
del proyecto con un par de recetas de ejemplo precargadas.

## Tests

```bash
uv run pytest -v
```

## Añadir dependencias

```bash
uv add <paquete>         # dependencia de producción
uv add --dev <paquete>   # dependencia de desarrollo (ej. herramientas de test/lint)
```
