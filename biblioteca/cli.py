"""Interfaz de línea de comandos (CLI) para Bibliopy.

Uso::

    python -m biblioteca.cli buscar --autor "García Márquez"
    python -m biblioteca.cli reportes
    python -m biblioteca.cli --estado datos/estado.json prestar 978-0307474728 E-001
    python -m biblioteca.cli --estado datos/estado.json devolver 978-0307474728 E-001
    python -m biblioteca.cli --estado datos/estado.json guardar
"""

from __future__ import annotations

import argparse
import logging
import sys
from pathlib import Path

from biblioteca.excepciones import BibliotecaError
from biblioteca.servicios.biblioteca import Biblioteca

ARCHIVO_DEFECTO = Path("datos/estado_biblioteca.json")


def construir_parser() -> argparse.ArgumentParser:
    """Construye el parser de argumentos del CLI."""
    parser = argparse.ArgumentParser(
        prog="bibliopy",
        description="Sistema de gestión de biblioteca (libros, usuarios y préstamos)",
    )
    parser.add_argument(
        "--estado",
        type=Path,
        default=ARCHIVO_DEFECTO,
        help=f"archivo JSON de estado (defecto: {ARCHIVO_DEFECTO})",
    )
    parser.add_argument(
        "--quiet",
        action="store_true",
        help="silencia el logging de operaciones",
    )
    sub = parser.add_subparsers(dest="comando", required=True)

    p_buscar = sub.add_parser("buscar", help="buscar libros en el catálogo")
    p_buscar.add_argument("--titulo", help="coincidencia parcial de título")
    p_buscar.add_argument("--autor", help="coincidencia parcial de autor")
    p_buscar.add_argument("--genero", help="género exacto")
    p_buscar.add_argument("--isbn", help="ISBN exacto")
    p_buscar.add_argument(
        "--solo-disponibles", action="store_true", help="solo libros con ejemplares libres"
    )

    p_prestar = sub.add_parser("prestar", help="prestar un libro a un usuario")
    p_prestar.add_argument("isbn")
    p_prestar.add_argument("usuario_id")

    p_devolver = sub.add_parser("devolver", help="devolver un libro prestado")
    p_devolver.add_argument("isbn")
    p_devolver.add_argument("usuario_id")

    sub.add_parser("reportes", help="mostrar reportes del sistema")
    sub.add_parser("guardar", help="guardar el estado en el archivo JSON")
    sub.add_parser("csv", help="exportar inventario e historial a CSV")

    return parser


def cargar_biblioteca(ruta: Path) -> Biblioteca:
    """Carga el estado; si no existe, arranca una biblioteca vacía."""
    if ruta.exists():
        return Biblioteca.cargar_estado(ruta)
    return Biblioteca()


def ejecutar_comando(biblioteca: Biblioteca, args: argparse.Namespace) -> int:
    """Ejecuta el subcomando seleccionado. Devuelve el código de salida."""
    if args.comando == "buscar":
        resultados = biblioteca.buscar_libros(
            titulo=args.titulo,
            autor=args.autor,
            genero=args.genero,
            isbn=args.isbn,
            solo_disponibles=args.solo_disponibles,
        )
        encontrados = list(resultados)
        if not encontrados:
            print("Sin resultados.")
        for libro in encontrados:
            disponible = f"{libro.cantidad_disponible}/{libro.cantidad_total} disp."
            print(f"  • {libro} — {disponible}")
        return 0

    if args.comando == "prestar":
        prestamo = biblioteca.prestar_libro(args.isbn, args.usuario_id)
        print(f"✅ {prestamo}")
        return 0

    if args.comando == "devolver":
        prestamo = biblioteca.devolver_libro(args.isbn, args.usuario_id)
        if prestamo.esta_atrasado:
            print(f"⚠ {prestamo} — devuelto con multa ${prestamo.multa:.2f}")
        else:
            print(f"✅ {prestamo} — devuelto a tiempo")
        return 0

    if args.comando == "reportes":
        print(f"📖 {biblioteca}")
        print("\n🏆 Más prestados:")
        for pos, (libro, veces) in enumerate(
            biblioteca.reporte_libros_mas_prestados(5), start=1
        ):
            print(f"  {pos}. {libro.titulo} ({veces})")
        deudas = biblioteca.usuarios_con_deuda()
        print("\n💸 Deudas:")
        for usuario_id, deuda in deudas.items():
            print(f"  • {usuario_id}: ${deuda:.2f}")
        if not deudas:
            print("  (sin deudas)")
        return 0

    if args.comando == "guardar":
        biblioteca.guardar_estado(args.estado)
        print(f"✅ Estado guardado en {args.estado}")
        return 0

    if args.comando == "csv":
        ruta = args.estado.with_suffix(".csv")
        biblioteca.exportar_reporte_csv(ruta)
        print(f"✅ Reporte exportado a {ruta}")
        return 0

    return 1  # inalcanzable: argparse exige un subcomando


def main(argv: list[str] | None = None) -> int:
    """Punto de entrada del CLI (devuelve un código de salida)."""
    args = construir_parser().parse_args(argv)
    logging.basicConfig(
        level=logging.WARNING if args.quiet else logging.ERROR,
    )
    try:
        biblioteca = cargar_biblioteca(args.estado)
        codigo = ejecutar_comando(biblioteca, args)
        # El estado persiste tras cada comando exitoso (salvo 'reportes'/consultas).
        if args.comando in {"prestar", "devolver", "guardar"}:
            biblioteca.guardar_estado(args.estado)
        return codigo
    except BibliotecaError as err:
        print(f"❌ {err}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
