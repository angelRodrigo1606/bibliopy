"""Demostración completa del sistema de biblioteca.

Ejecutar con::

    python -m biblioteca.main
"""

from __future__ import annotations

import logging
from datetime import timedelta
from pathlib import Path

from biblioteca.excepciones import (
    BibliotecaError,
    LibroNoDisponibleError,
    LimitePrestamosError,
)
from biblioteca.modelos import Bibliotecario, Estudiante, Libro, Profesor
from biblioteca.modelos.prestamo import DIAS_PRESTAMO_DEFECTO, Prestamo, ahora
from biblioteca.servicios.biblioteca import Biblioteca

logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")

ARCHIVO_ESTADO = Path("datos/estado_biblioteca.json")
ARCHIVO_REPORTE = Path("datos/reporte_inventario.csv")


def poblar_biblioteca(biblioteca: Biblioteca) -> Biblioteca:
    """Carga libros y usuarios de ejemplo en la biblioteca."""
    catalogo = [
        Libro("978-0307474728", "Cien años de soledad", "Gabriel García Márquez", 1967, "Novela", 3),
        Libro("978-0140449136", "La Odisea", "Homero", -750, "Épica", 2),
        Libro("978-0451524935", "1984", "George Orwell", 1949, "Distopía", 2),
        Libro("978-8437604947", "Don Quijote de la Mancha", "Miguel de Cervantes", 1605, "Novela", 1),
        Libro("978-0141439587", "Orgullo y prejuicio", "Jane Austen", 1813, "Novela", 2),
        Libro("978-9588837546", "Rayuela", "Julio Cortázar", 1963, "Novela", 1),
    ]
    for libro in catalogo:
        biblioteca.agregar_libro(libro)

    biblioteca.registrar_usuario(Estudiante("E-001", "Ana Torres", "ana.torres@escuela.edu"))
    biblioteca.registrar_usuario(Estudiante("E-002", "Bruno Díaz", "bruno.diaz@escuela.edu"))
    biblioteca.registrar_usuario(Profesor("P-001", "Carla Núñez", "carla.nunez@uni.edu"))
    biblioteca.registrar_usuario(Profesor("P-002", "Damián Ríos", "damian.rios@uni.edu"))
    biblioteca.registrar_usuario(Bibliotecario("B-001", "Elena Vargas", "elena.vargas@biblio.edu"))
    return biblioteca


def demostrar_prestamos(biblioteca: Biblioteca) -> None:
    """Préstamos, devoluciones y manejo de excepciones en vivo."""
    print("\n" + "=" * 70)
    print("🔄 PRÉSTAMOS Y DEVOLUCIONES")
    print("=" * 70)

    biblioteca.prestar_libro("978-0307474728", "E-001")
    biblioteca.prestar_libro("978-0451524935", "E-001")
    biblioteca.prestar_libro("978-0140449136", "P-001")
    biblioteca.prestar_libro("978-0141439587", "P-002")
    biblioteca.prestar_libro("978-9588837546", "P-002")
    print(f"Estado: {biblioteca}")

    # Devolución a tiempo (sin multa)
    prestamo = biblioteca.devolver_libro("978-0451524935", "E-001")
    print(f"Devuelto a tiempo → multa: ${prestamo.multa:.2f}")

    # Devolución ATRASADA: forzamos un préstamo vencido en el historial
    prestamo_viejo = Prestamo(
        "978-0307474728",
        "E-002",
        fecha_prestamo=ahora() - timedelta(days=DIAS_PRESTAMO_DEFECTO + 6),
    )
    biblioteca._prestamos.append(prestamo_viejo)
    biblioteca._activos[("E-002", "978-0307474728")] = prestamo_viejo
    biblioteca.obtener_usuario("E-002").libros_prestados.append("978-0307474728")
    biblioteca.obtener_libro("978-0307474728")._cantidad_disponible -= 1
    prestamo_atrasado = biblioteca.devolver_libro("978-0307474728", "E-002")
    print(
        f"Devuelto con {prestamo_atrasado.dias_atraso} día(s) de atraso "
        f"→ multa: ${prestamo_atrasado.multa:.2f}"
    )

    # Préstamo activo y ATRASADO (sin devolver): aparecerá en el reporte de deudas
    biblioteca.prestar_libro("978-0451524935", "E-002")
    prestamo_deuda = biblioteca._activos[("E-002", "978-0451524935")]
    prestamo_deuda.fecha_devolucion_esperada = ahora() - timedelta(days=3)
    print(
        f"Préstamo activo atrasado de {biblioteca.obtener_usuario('E-002').nombre} "
        f"→ adeuda ${prestamo_deuda.multa:.2f}"
    )

    # Excepciones esperadas, capturadas con la base común BibliotecaError
    print("\n--- Manejo de excepciones ---")
    escenarios = [
        ("Estudiante llega a su límite (3 libros)", "978-0451524935", "E-001"),
        ("ISBN inexistente", "978-0000000000", "E-001"),
        ("Libro agotado (ambos ejemplares prestados)", "978-0141439587", "P-001"),
    ]
    biblioteca.prestar_libro("978-0141439587", "E-001")  # Ana: 2 libros
    biblioteca.prestar_libro("978-8437604947", "E-001")  # Ana: 3 libros (su límite)
    for descripcion, isbn, usuario_id in escenarios:
        try:
            biblioteca.prestar_libro(isbn, usuario_id)
        except (LibroNoDisponibleError, LimitePrestamosError) as err:
            print(f"⚠ {descripcion}: {err}")
        except BibliotecaError as err:
            print(f"⚠ {descripcion}: {err}")


def demostrar_busquedas(biblioteca: Biblioteca) -> None:
    """Búsquedas flexibles (título, autor, género, ISBN)."""
    print("\n" + "=" * 70)
    print("🔍 BÚSQUEDAS")
    print("=" * 70)

    print("\nPor autor 'García Márquez':")
    for libro in biblioteca.buscar_libros(autor="García Márquez"):
        print(f"  • {libro}")

    print("\nPor género 'Novela' (solo disponibles):")
    for libro in biblioteca.buscar_libros(genero="Novela", solo_disponibles=True):
        print(f"  • {libro} — {libro.cantidad_disponible}/{libro.cantidad_total} disponibles")

    print("\nPor título parcial 'quijote':")
    for libro in biblioteca.buscar_libros(titulo="quijote"):
        print(f"  • {libro}")


def demostrar_reportes(biblioteca: Biblioteca) -> None:
    """Reportes: más prestados, deudas, inventario y préstamos por género."""
    print("\n" + "=" * 70)
    print("📊 REPORTES")
    print("=" * 70)

    print("\n🏆 Libros más prestados:")
    for posicion, (libro, veces) in enumerate(biblioteca.reporte_libros_mas_prestados(3), start=1):
        print(f"  {posicion}. {libro.titulo} — {veces} préstamo(s)")

    print("\n💸 Usuarios con deuda (multas por atraso):")
    deudas = biblioteca.usuarios_con_deuda()
    if not deudas:
        print("  (nadie debe multas)")
    for usuario_id, deuda in deudas.items():
        usuario = biblioteca.obtener_usuario(usuario_id)
        print(f"  • {usuario.nombre} [{usuario_id}] debe ${deuda:.2f}")

    print("\n📚 Inventario (enumerate + zip):")
    for posicion, titulo, disponibles, total in biblioteca.resumen_inventario():
        print(f"  {posicion:>2}. {titulo:<30} {disponibles}/{total}")

    print("\n🏷 Préstamos por género:")
    for genero, cantidad in biblioteca.prestamos_por_genero().items():
        print(f"  • {genero}: {cantidad}")

    print("\n👥 Usuarios con préstamos activos:")
    for usuario in biblioteca.usuarios_con_prestamos_activos():
        print(f"  • {usuario} → {len(usuario.libros_prestados)} libro(s)")

    print("\n🕐 Historial (generador lazy, primeros 3):")
    for prestamo in biblioteca.historial_prestamos(limite=3):
        print(f"  • {prestamo}")


def demostrar_administracion(biblioteca: Biblioteca) -> None:
    """El bibliotecario administra el catálogo; otros roles no pueden."""
    print("\n" + "=" * 70)
    print("🛡 ADMINISTRACIÓN DEL CATÁLOGO")
    print("=" * 70)

    elena = biblioteca.obtener_usuario("B-001")
    ana = biblioteca.obtener_usuario("E-001")

    nuevo = Libro("978-0804171355", "La casa de los espíritus", "Isabel Allende", 1982, "Novela", 2)
    biblioteca.agregar_libro(nuevo)
    print(f"Agregado (por {elena.nombre}): {nuevo}")

    try:
        biblioteca.eliminar_libro("978-0804171355", solicitante=ana)
    except PermissionError as err:
        print(f"⚠ {err}")

    biblioteca.eliminar_libro("978-0804171355", solicitante=elena)
    print("Eliminado correctamente por el bibliotecario.")


def demostrar_persistencia(biblioteca: Biblioteca) -> None:
    """Guarda y recarga el estado completo; exporta reportes CSV."""
    print("\n" + "=" * 70)
    print("💾 PERSISTENCIA")
    print("=" * 70)

    biblioteca.guardar_estado(ARCHIVO_ESTADO)
    print(f"Estado guardado en {ARCHIVO_ESTADO}")

    restaurada = Biblioteca.cargar_estado(ARCHIVO_ESTADO)
    print(f"Estado recargado: {restaurada}")
    assert restaurada.total_libros == biblioteca.total_libros
    assert restaurada.prestamos_activos == biblioteca.prestamos_activos
    print(
        f"Verificado round-trip: {restaurada.total_libros} títulos, "
        f"{restaurada.total_usuarios} usuarios, {restaurada.prestamos_activos} préstamos activos"
    )

    biblioteca.exportar_reporte_csv(ARCHIVO_REPORTE)
    print(f"Reporte exportado a {ARCHIVO_REPORTE} (+ {ARCHIVO_REPORTE.with_suffix('.prestamos.csv')})")


def main() -> None:
    """Flujo completo de la demostración del sistema."""
    print("=" * 70)
    print("📚 BIBLIOPY — Sistema de Gestión de Biblioteca")
    print("=" * 70)

    biblioteca = poblar_biblioteca(Biblioteca("Biblioteca Central"))
    print(f"\nSistema listo: {biblioteca}")

    demostrar_prestamos(biblioteca)
    demostrar_busquedas(biblioteca)
    demostrar_reportes(biblioteca)
    demostrar_administracion(biblioteca)
    demostrar_persistencia(biblioteca)

    print("\n✅ Demostración completada.")


if __name__ == "__main__":
    main()
