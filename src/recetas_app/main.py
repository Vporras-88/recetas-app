"""Punto de entrada de la aplicación: crea la conexión y arranca el controlador."""

from __future__ import annotations

from recetas_app.controllers import AppController
from recetas_app.database.connection import create_connection
from recetas_app.database.seed import seed_if_empty


def main() -> None:
    connection = create_connection()
    try:
        seed_if_empty(connection)
        AppController(connection).run()
    except (KeyboardInterrupt, EOFError):
        print("\n\n¡Hasta la próxima!")
    finally:
        connection.close()


if __name__ == "__main__":
    main()
