"""Tests del CLI (argparse) con estados temporales."""

from __future__ import annotations

import csv
import json
from pathlib import Path

import pytest

from biblioteca.cli import main
from biblioteca.modelos.libro import Libro
from biblioteca.modelos.usuario import Estudiante
from biblioteca.servicios.biblioteca import Biblioteca


@pytest.fixture
def estado(tmp_path: Path) -> Path:
    """Archivo JSON con una biblioteca mínima ya poblada."""
    biblio = Biblioteca("CLI Test")
    biblio.agregar_libro(
        Libro("978-0307474728", "Cien años de soledad", "García Márquez", 1967, "Novela", 3)
    )
    biblio.registrar_usuario(Estudiante("E-001", "Ana", "ana@e.edu"))
    ruta = tmp_path / "estado.json"
    biblio.guardar_estado(ruta)
    return ruta


class TestConsultas:
    def test_buscar_por_autor(self, estado: Path, capsys: pytest.CaptureFixture) -> None:
        codigo = main(["--estado", str(estado), "buscar", "--autor", "garcía"])
        salida = capsys.readouterr().out
        assert codigo == 0
        assert "Cien años de soledad" in salida

    def test_buscar_sin_resultados(self, estado, capsys) -> None:
        codigo = main(["--estado", str(estado), "buscar", "--autor", "nadie"])
        assert codigo == 0
        assert "Sin resultados." in capsys.readouterr().out

    def test_reportes(self, estado, capsys) -> None:
        codigo = main(["--estado", str(estado), "reportes"])
        assert codigo == 0
        salida = capsys.readouterr().out
        assert "Más prestados" in salida and "sin deudas" in salida


class TestOperaciones:
    def test_prestar_persiste_estado(self, estado: Path, capsys) -> None:
        codigo = main(["--estado", str(estado), "prestar", "978-0307474728", "E-001"])
        assert codigo == 0
        contenido = json.loads(estado.read_text(encoding="utf-8"))
        assert len(contenido["prestamos"]) == 1
        assert contenido["libros"][0]["cantidad_disponible"] == 2

    def test_prestar_error_retorna_1(self, estado, capsys) -> None:
        codigo = main(["--estado", str(estado), "prestar", "978-0000000000", "E-001"])
        assert codigo == 1
        assert "❌" in capsys.readouterr().err

    def test_devolver(self, estado: Path) -> None:
        main(["--estado", str(estado), "prestar", "978-0307474728", "E-001"])
        codigo = main(["--estado", str(estado), "devolver", "978-0307474728", "E-001"])
        assert codigo == 0
        contenido = json.loads(estado.read_text(encoding="utf-8"))
        assert contenido["libros"][0]["cantidad_disponible"] == 3

    def test_devolver_sin_prestamo(self, estado) -> None:
        codigo = main(["--estado", str(estado), "devolver", "978-0307474728", "E-001"])
        assert codigo == 1

    def test_exportar_csv(self, estado: Path) -> None:
        codigo = main(["--estado", str(estado), "csv"])
        assert codigo == 0
        ruta_csv = estado.with_suffix(".csv")
        with ruta_csv.open(encoding="utf-8") as fh:
            filas = list(csv.DictReader(fh))
        assert len(filas) == 1
        assert filas[0]["titulo"] == "Cien años de soledad"


class TestParser:
    def test_sin_comando_es_error(self) -> None:
        with pytest.raises(SystemExit):
            main(["--estado", "x.json"])

    def test_estado_inexistente_arranca_vacia(self, tmp_path, capsys) -> None:
        codigo = main(["--estado", str(tmp_path / "nuevo.json"), "reportes"])
        assert codigo == 0
        assert "0 títulos" in capsys.readouterr().out
