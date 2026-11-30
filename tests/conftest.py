"""Fixtures compartidas por toda la suite de tests."""

from __future__ import annotations

from datetime import datetime, timedelta

import pytest

import biblioteca.modelos.prestamo as prestamo_mod
from biblioteca.modelos.libro import Libro
from biblioteca.modelos.prestamo import Prestamo
from biblioteca.modelos.usuario import Bibliotecario, Estudiante, Profesor
from biblioteca.servicios.biblioteca import Biblioteca

ISBN_CIEN = "978-0307474728"
ISBN_1984 = "978-0451524935"
ISBN_ODISEA = "978-0140449136"
ISBN_QUIJOTE = "978-8437604947"
ISBN_RAYUELA = "978-9588837546"


@pytest.fixture
def libro() -> Libro:
    """Un libro con 3 ejemplares."""
    return Libro(ISBN_CIEN, "Cien años de soledad", "Gabriel García Márquez", 1967, "Novela", 3)


@pytest.fixture
def estudiante() -> Estudiante:
    return Estudiante("E-001", "Ana Torres", "ana@escuela.edu")


@pytest.fixture
def profesor() -> Profesor:
    return Profesor("P-001", "Carla Núñez", "carla@uni.edu")


@pytest.fixture
def bibliotecario() -> Bibliotecario:
    return Bibliotecario("B-001", "Elena Vargas", "elena@biblio.edu")


@pytest.fixture
def biblioteca(libro: Libro, estudiante: Estudiante) -> Biblioteca:
    """Biblioteca con un libro y una estudiante registrados."""
    biblio = Biblioteca("Test")
    biblio.agregar_libro(libro)
    biblio.agregar_libro(
        Libro(ISBN_1984, "1984", "George Orwell", 1949, "Distopía", 2)
    )
    biblio.registrar_usuario(estudiante)
    return biblio


@pytest.fixture
def fecha_fija():
    """Congela ``ahora()`` en un instante conocido y lo restaura al salir."""
    momento = datetime(2026, 6, 1, 12, 0, tzinfo=prestamo_mod.ZONA_HORARIA)
    original = prestamo_mod.ahora

    def _ahora() -> datetime:
        return momento

    prestamo_mod.ahora = _ahora
    yield momento
    prestamo_mod.ahora = original


@pytest.fixture
def prestamo_atrasado(fecha_fija) -> Prestamo:
    """Préstamo activo con 4 días de atraso (requiere fecha_fija)."""
    fecha_prestamo = fecha_fija - timedelta(days=18)  # 14 de plazo + 4 de atraso
    return Prestamo(ISBN_CIEN, "E-001", fecha_prestamo=fecha_prestamo)
