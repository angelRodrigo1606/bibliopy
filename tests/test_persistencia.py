"""Tests de persistencia: JSON round-trip y exportación CSV."""

from __future__ import annotations

import csv
import json
from datetime import timedelta
from pathlib import Path

import pytest

import biblioteca.modelos.prestamo as prestamo_mod
from biblioteca.excepciones import PersistenciaError
from biblioteca.modelos.libro import Libro
from biblioteca.modelos.usuario import Bibliotecario, Estudiante, Profesor
from biblioteca.servicios.biblioteca import Biblioteca

from .conftest import ISBN_1984, ISBN_CIEN


@pytest.fixture
def biblioteca_poblada(biblioteca: Biblioteca, profesor: Profesor, bibliotecario: Bibliotecario) -> Biblioteca:
    """Biblioteca con préstamos devueltos y activos."""
    biblioteca.registrar_usuario(profesor)
    biblioteca.registrar_usuario(bibliotecario)
    biblioteca.prestar_libro(ISBN_CIEN, "E-001")
    biblioteca.devolver_libro(ISBN_CIEN, "E-001")
    biblioteca.prestar_libro(ISBN_1984, "P-001")
    return biblioteca


class TestGuardarCargar:
    def test_round_trip_estado(self, biblioteca_poblada: Biblioteca, tmp_path: Path) -> None:
        ruta = tmp_path / "estado.json"
        biblioteca_poblada.guardar_estado(ruta)

        restaurada = Biblioteca.cargar_estado(ruta)
        assert restaurada.nombre == biblioteca_poblada.nombre
        assert restaurada.total_libros == biblioteca_poblada.total_libros
        assert restaurada.total_usuarios == biblioteca_poblada.total_usuarios
        assert restaurada.prestamos_activos == biblioteca_poblada.prestamos_activos

    def test_round_trip_tipos_de_usuario(self, biblioteca_poblada, tmp_path) -> None:
        ruta = tmp_path / "estado.json"
        biblioteca_poblada.guardar_estado(ruta)
        restaurada = Biblioteca.cargar_estado(ruta)

        assert isinstance(restaurada.obtener_usuario("E-001"), Estudiante)
        assert isinstance(restaurada.obtener_usuario("P-001"), Profesor)
        assert isinstance(restaurada.obtener_usuario("B-001"), Bibliotecario)
        assert restaurada.obtener_usuario("E-001").limite_prestamos == 3

    def test_estado_prestamos_activo(self, biblioteca_poblada, tmp_path) -> None:
        ruta = tmp_path / "estado.json"
        biblioteca_poblada.guardar_estado(ruta)
        restaurada = Biblioteca.cargar_estado(ruta)

        assert restaurada.prestamos_activos == 1
        profesor = restaurada.obtener_usuario("P-001")
        assert ISBN_1984 in profesor.libros_prestados
        assert restaurada.obtener_libro(ISBN_1984).cantidad_disponible == 1

    def test_estado_crea_directorios_padre(self, biblioteca, tmp_path: Path) -> None:
        ruta = tmp_path / "a" / "b" / "estado.json"
        biblioteca.guardar_estado(ruta)
        assert ruta.exists()

    def test_cargar_inexistente_lanza_error_con_causa(self, tmp_path: Path) -> None:
        with pytest.raises(PersistenciaError) as info:
            Biblioteca.cargar_estado(tmp_path / "no_existe.json")
        assert isinstance(info.value.__cause__, FileNotFoundError)

    def test_cargar_json_malo_lanza_error_con_causa(self, tmp_path: Path) -> None:
        ruta = tmp_path / "malo.json"
        ruta.write_text("{esto no es json", encoding="utf-8")
        with pytest.raises(PersistenciaError) as info:
            Biblioteca.cargar_estado(ruta)
        assert isinstance(info.value.__cause__, json.JSONDecodeError)

    def test_cargar_json_sin_clave_lanza_error(self, tmp_path: Path) -> None:
        ruta = tmp_path / "incompleto.json"
        ruta.write_text(json.dumps({"nombre": "X"}), encoding="utf-8")
        with pytest.raises(PersistenciaError):
            Biblioteca.cargar_estado(ruta)

    def test_guardar_funciona_tras_mutar(self, biblioteca, tmp_path) -> None:
        """deepcopy evita que una mutación durante la serialización corrompa el estado."""
        ruta = tmp_path / "estado.json"
        biblioteca.guardar_estado(ruta)
        cargada = Biblioteca.cargar_estado(ruta)
        cargada.agregar_libro(Libro("978-0000000009", "Nuevo", "Autor", 2000, "G", 1))
        cargada.guardar_estado(ruta)
        final = Biblioteca.cargar_estado(ruta)
        assert final.obtener_libro("978-0000000009").titulo == "Nuevo"


class TestCSV:
    def test_exportar_inventario(self, biblioteca_poblada, tmp_path: Path) -> None:
        ruta = tmp_path / "reporte.csv"
        biblioteca_poblada.exportar_reporte_csv(ruta, incluir_prestamos=False)

        with ruta.open(encoding="utf-8") as fh:
            filas = list(csv.DictReader(fh))
        assert len(filas) == 2
        assert {fila["titulo"] for fila in filas} == {"Cien años de soledad", "1984"}
        fila_1984 = next(f for f in filas if f["titulo"] == "1984")
        assert fila_1984["disponibles"] == "1"
        assert fila_1984["total"] == "2"

    def test_exportar_historial_prestamos(self, biblioteca_poblada, tmp_path: Path) -> None:
        ruta = tmp_path / "reporte.csv"
        biblioteca_poblada.exportar_reporte_csv(ruta)

        ruta_prestamos = ruta.with_suffix(".prestamos.csv")
        with ruta_prestamos.open(encoding="utf-8") as fh:
            filas = list(csv.DictReader(fh))
        assert len(filas) == 2
        activa = next(f for f in filas if f["usuario_id"] == "P-001")
        assert activa["libro_isbn"] == "1984"
        assert activa["devolucion"] == ""  # sigue activo

    def test_exportar_atrasado_registra_multa(
        self, biblioteca_poblada, tmp_path, fecha_fija
    ) -> None:
        prestamo_activo = biblioteca_poblada._activos[("P-001", ISBN_1984)]
        prestamo_activo.fecha_devolucion_esperada = fecha_fija - timedelta(days=5)

        ruta = tmp_path / "reporte.csv"
        biblioteca_poblada.exportar_reporte_csv(ruta)
        with ruta.with_suffix(".prestamos.csv").open(encoding="utf-8") as fh:
            filas = list(csv.DictReader(fh))
        atrasada = next(f for f in filas if f["usuario_id"] == "P-001")
        assert atrasada["atraso_dias"] == "5"
        assert atrasada["multa"] == "2.50"
