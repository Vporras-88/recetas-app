"""Vista genérica: impresión de menús y helpers de entrada por consola.

Esta capa solo hace I/O de texto (print/input). No conoce SQL ni contiene
lógica de negocio: se limita a mostrar información y devolver lo que el
usuario escribió, ya con validaciones básicas de formato.
"""

from __future__ import annotations


def mostrar_titulo(titulo: str) -> None:
    print()
    print("=" * len(titulo))
    print(titulo)
    print("=" * len(titulo))


def mostrar_menu(titulo: str, opciones: dict[str, str]) -> str:
    """Imprime un menú (opciones = {clave: etiqueta}) y devuelve la clave elegida."""
    mostrar_titulo(titulo)
    for clave, etiqueta in opciones.items():
        print(f" {clave}) {etiqueta}")
    return input("\n> Elige una opción: ").strip()


def mostrar_mensaje(mensaje: str) -> None:
    print(f"\n{mensaje}")


def mostrar_error(mensaje: str) -> None:
    print(f"\n⚠️  {mensaje}")


def pausar() -> None:
    input("\n(Pulsa Enter para continuar) ")


def leer_texto(etiqueta: str, obligatorio: bool = True, actual: str | None = None) -> str | None:
    """Pide una línea de texto. Si `actual` se pasa, Enter en blanco lo conserva."""
    sufijo = f" [{actual}]" if actual is not None else ""
    while True:
        valor = input(f"{etiqueta}{sufijo}: ").strip()
        if not valor and actual is not None:
            return actual
        if not valor and not obligatorio:
            return None
        if not valor:
            print("  Este campo es obligatorio.")
            continue
        return valor


def leer_entero(
    etiqueta: str, obligatorio: bool = True, actual: int | None = None
) -> int | None:
    sufijo = f" [{actual}]" if actual is not None else ""
    while True:
        valor = input(f"{etiqueta}{sufijo}: ").strip()
        if not valor and actual is not None:
            return actual
        if not valor and not obligatorio:
            return None
        try:
            return int(valor)
        except ValueError:
            print("  Introduce un número entero válido.")


def leer_decimal(etiqueta: str, obligatorio: bool = True) -> float | None:
    while True:
        valor = input(f"{etiqueta}: ").strip()
        if not valor and not obligatorio:
            return None
        try:
            return float(valor.replace(",", "."))
        except ValueError:
            print("  Introduce un número válido (ej. 1.5).")


def leer_opcion_de_lista(
    etiqueta: str, opciones_validas: list[str], actual: str | None = None
) -> str:
    opciones_texto = "/".join(opciones_validas)
    sufijo = f" [{actual}]" if actual is not None else ""
    while True:
        valor = input(f"{etiqueta} ({opciones_texto}){sufijo}: ").strip().lower()
        if not valor and actual is not None:
            return actual
        if valor in opciones_validas:
            return valor
        print(f"  Opción no válida. Elige una de: {opciones_texto}")


def confirmar(pregunta: str) -> bool:
    respuesta = input(f"{pregunta} (s/n): ").strip().lower()
    return respuesta in ("s", "si", "sí", "y", "yes")
