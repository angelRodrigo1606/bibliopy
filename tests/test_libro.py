"""Tests del modelo Libro."""

from __future__ import annotations

import pytest

from biblioteca.modelos.libro import Libro


class TestCreacion:
    def test_atributos_basicos(self, libro: Libro) -> None:
        assert libro.isbn == "978-0307474728"
        assert libro.titulo == "Cien años de soledad"
        assert libro.autor == "Gabriel García Márquez"
        assert libro.anio == 1967
        assert libro.genero == "Novela"
        assert libro.cantidad_total == 3

    @pytest.mark.parametrize(
        "isbn",
        ["978-0307474728", "0-307-47472-6", "9780140449136"],
    )
    def test_isbn_validos(self, isbn: str) -> None:
        Libro(isbn, "Título", "Autor", 2000, "Género", 1)

    @pytest.mark.parametrize(
        "isbn",
        ["", "abc-def", "978-XXXXXXX-X"],
    )
    def test_isbn_invalidos_lanzan_error(self, isbn: str) -> None:
        with pytest.raises(ValueError):
            Libro(isbn, "Título", "Autor", 2000, "Género", 1)

    def test_cantidad_total_invalida(self) -> None:
        with pytest.raises(ValueError):
            Libro("978-0307474728", "T", "A", 2000, "G", 0)


class TestEncapsulamiento:
    def test_disponible_inicia_en_total(self, libro: Libro) -> None:
        assert libro.cantidad_disponible == libro.cantidad_total

    def test_setter_rechaza_negativos(self, libro: Libro) -> None:
        with pytest.raises(ValueError):
            libro.cantidad_disponible = -1

    def test_setter_rechaza_exceso(self, libro: Libro) -> None:
        with pytest.raises(ValueError):
            libro.cantidad_disponible = 99

    def test_titulo_vacio_rechazado(self, libro: Libro) -> None:
        with pytest.raises(ValueError):
            libro.titulo = "   "

    def test_esta_disponible(self, libro: Libro) -> None:
        assert libro.esta_disponible
        libro.cantidad_disponible = 0
        assert not libro.esta_disponible


class TestPrestamos:
    def test_prestar_descuenta(self, libro: Libro) -> None:
        libro.prestar_ejemplar()
        assert libro.cantidad_disponible == 2

    def test_prestar_agotado_lanza_error(self, libro: Libro) -> None:
        libro.cantidad_disponible = 0
        with pytest.raises(ValueError):
            libro.prestar_ejemplar()

    def test_devolver_incrementa(self, libro: Libro) -> None:
        libro.prestar_ejemplar()
        libro.devolver_ejemplar()
        assert libro.cantidad_disponible == 3

    def test_devolver_sin_prestamo_lanza_error(self, libro: Libro) -> None:
        with pytest.raises(ValueError):
            libro.devolver_ejemplar()

    def test_contador_veces_prestado(self, libro: Libro) -> None:
        for _ in range(3):
            libro.prestar_ejemplar()
        assert libro.veces_prestado == 3


class TestMetodosEspeciales:
    def test_eq_por_isbn(self, libro: Libro) -> None:
        otro = Libro("978-0307474728", "Otro título", "Otro autor", 2000, "G", 1)
        assert libro == otro

    def test_eq_con_otro_tipo_es_not_implemented(self, libro: Libro) -> None:
        assert (libro == "978-0307474728") is False

    def test_hash_coherente_con_eq(self, libro: Libro) -> None:
        otro = Libro("978-0307474728", "Otro", "Otro", 2000, "G", 1)
        assert len({libro, otro}) == 1

    def test_lt_por_titulo(self) -> None:
        b = Libro("978-0451524935", "Alfa", "X", 2000, "G", 1)
        a = Libro("978-0307474728", "Beta", "X", 2000, "G", 1)
        assert b < a
        assert sorted([a, b]) == [b, a]

    def test_str_contiene_titulo(self, libro: Libro) -> None:
        assert "Cien años de soledad" in str(libro)
        assert "Libro(" in repr(libro)


class TestSerializacion:
    def test_round_trip(self, libro: Libro) -> None:
        assert Libro.desde_dict(libro.a_dict()) == libro

    def test_round_trip_con_estado(self, libro: Libro) -> None:
        libro.prestar_ejemplar()
        restaurado = Libro.desde_dict(libro.a_dict())
        assert restaurado.cantidad_disponible == 2
        assert restaurado.veces_prestado == 1
