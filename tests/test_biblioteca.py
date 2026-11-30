"""Tests del servicio Biblioteca (núcleo del sistema)."""

from __future__ import annotations

from datetime import timedelta

import pytest

import biblioteca.modelos.prestamo as prestamo_mod
from biblioteca.excepciones import (
    LibroNoDisponibleError,
    LibroNoEncontradoError,
    LimitePrestamosError,
    OperacionInvalidaError,
    PrestamoNoEncontradoError,
    UsuarioNoEncontradoError,
)
from biblioteca.modelos.libro import Libro
from biblioteca.modelos.usuario import Bibliotecario, Estudiante, Profesor
from biblioteca.servicios.biblioteca import Biblioteca

from .conftest import ISBN_1984, ISBN_CIEN


class TestCatalogo:
    def test_agregar_libro(self, biblioteca: Biblioteca, libro: Libro) -> None:
        assert ISBN_CIEN in biblioteca
        assert biblioteca.total_libros == 2

    def test_agregar_duplicado_lanza_error(self, biblioteca: Biblioteca, libro: Libro) -> None:
        with pytest.raises(OperacionInvalidaError):
            biblioteca.agregar_libro(libro)

    def test_eliminar_libro_sin_prestamos(self, biblioteca, bibliotecario) -> None:
        biblioteca.eliminar_libro(ISBN_1984, solicitante=bibliotecario)
        assert ISBN_1984 not in biblioteca

    def test_eliminar_libro_prestado_lanza_error(
        self, biblioteca, bibliotecario, estudiante
    ) -> None:
        biblioteca.prestar_libro(ISBN_1984, estudiante.usuario_id)
        with pytest.raises(OperacionInvalidaError):
            biblioteca.eliminar_libro(ISBN_1984, solicitante=bibliotecario)

    def test_eliminar_sin_permiso(self, biblioteca, estudiante) -> None:
        with pytest.raises(PermissionError):
            biblioteca.eliminar_libro(ISBN_1984, solicitante=estudiante)

    def test_eliminar_sin_solicitante(self, biblioteca) -> None:
        with pytest.raises(PermissionError):
            biblioteca.eliminar_libro(ISBN_1984)

    def test_len_e_iter_ordenados(self, biblioteca: Biblioteca) -> None:
        assert len(biblioteca) == biblioteca.total_libros
        titulos = [libro.titulo for libro in biblioteca]
        assert titulos == sorted(titulos)


class TestUsuarios:
    def test_registrar_usuario(self, biblioteca, estudiante) -> None:
        assert biblioteca.obtener_usuario("E-001") == estudiante

    def test_registrar_duplicado_lanza_error(self, biblioteca, estudiante) -> None:
        with pytest.raises(OperacionInvalidaError):
            biblioteca.registrar_usuario(estudiante)

    def test_obtener_usuario_inexistente(self, biblioteca) -> None:
        with pytest.raises(UsuarioNoEncontradoError) as info:
            biblioteca.obtener_usuario("X-999")
        assert info.value.usuario_id == "X-999"


class TestPrestamos:
    def test_prestar_libro(self, biblioteca, estudiante) -> None:
        prestamo = biblioteca.prestar_libro(ISBN_CIEN, estudiante.usuario_id)
        assert prestamo.esta_activo
        assert biblioteca.obtener_libro(ISBN_CIEN).cantidad_disponible == 2
        assert ISBN_CIEN in estudiante.libros_prestados

    def test_prestar_libro_inexistente(self, biblioteca, estudiante) -> None:
        with pytest.raises(LibroNoEncontradoError):
            biblioteca.prestar_libro("978-0000000000", estudiante.usuario_id)

    def test_prestar_a_usuario_inexistente(self, biblioteca) -> None:
        with pytest.raises(UsuarioNoEncontradoError):
            biblioteca.prestar_libro(ISBN_CIEN, "X-999")

    def test_prestar_agotado(self, biblioteca, estudiante, profesor) -> None:
        # 1984 tiene 2 ejemplares
        biblioteca.registrar_usuario(profesor)
        biblioteca.prestar_libro(ISBN_1984, estudiante.usuario_id)
        biblioteca.prestar_libro(ISBN_1984, profesor.usuario_id)
        biblioteca.registrar_usuario(Estudiante("E-777", "Otros", "o@e.edu"))
        with pytest.raises(LibroNoDisponibleError):
            biblioteca.prestar_libro(ISBN_1984, "E-777")

    def test_mismo_libro_dos_veces_mismo_usuario(self, biblioteca, estudiante) -> None:
        biblioteca.prestar_libro(ISBN_CIEN, estudiante.usuario_id)
        with pytest.raises(OperacionInvalidaError):
            biblioteca.prestar_libro(ISBN_CIEN, estudiante.usuario_id)

    @pytest.mark.parametrize(
        "clase, limite",
        [(Estudiante, 3), (Profesor, 5)],
    )
    def test_limite_por_rol(self, biblioteca, clase, limite) -> None:
        usuario = clase("X-1", "Nombre", "x@y.com")
        biblioteca.registrar_usuario(usuario)
        for i in range(limite):
            isbn = f"978-000000000{i}"
            biblioteca.agregar_libro(Libro(isbn, f"Título {i}", "Autor", 2000, "G", 1))
            biblioteca.prestar_libro(isbn, usuario.usuario_id)
        biblioteca.agregar_libro(Libro("978-0000000009", "Extra", "Autor", 2000, "G", 1))
        with pytest.raises(LimitePrestamosError):
            biblioteca.prestar_libro("978-0000000009", usuario.usuario_id)

    def test_bibliotecario_sin_limite(self, biblioteca, bibliotecario) -> None:
        biblioteca.registrar_usuario(bibliotecario)
        for i in range(8):
            isbn = f"978-000000000{i}"
            biblioteca.agregar_libro(Libro(isbn, f"Título {i}", "Autor", 2000, "G", 1))
            biblioteca.prestar_libro(isbn, bibliotecario.usuario_id)
        assert len(bibliotecario.libros_prestados) == 8

    def test_devolver_libro(self, biblioteca, estudiante) -> None:
        biblioteca.prestar_libro(ISBN_CIEN, estudiante.usuario_id)
        prestamo = biblioteca.devolver_libro(ISBN_CIEN, estudiante.usuario_id)
        assert not prestamo.esta_activo
        assert biblioteca.obtener_libro(ISBN_CIEN).cantidad_disponible == 3
        assert ISBN_CIEN not in estudiante.libros_prestados

    def test_devolver_sin_prestamo_activo(self, biblioteca, estudiante) -> None:
        with pytest.raises(PrestamoNoEncontradoError):
            biblioteca.devolver_libro(ISBN_CIEN, estudiante.usuario_id)

    def test_devolver_doble_veces(self, biblioteca, estudiante) -> None:
        biblioteca.prestar_libro(ISBN_CIEN, estudiante.usuario_id)
        biblioteca.devolver_libro(ISBN_CIEN, estudiante.usuario_id)
        with pytest.raises(PrestamoNoEncontradoError):
            biblioteca.devolver_libro(ISBN_CIEN, estudiante.usuario_id)


class TestBusquedas:
    def test_buscar_por_autor(self, biblioteca) -> None:
        resultados = list(biblioteca.buscar_libros(autor="orwell"))
        assert [libro.titulo for libro in resultados] == ["1984"]

    def test_buscar_por_titulo_parcial(self, biblioteca) -> None:
        assert len(list(biblioteca.buscar_libros(titulo="años"))) == 1

    def test_buscar_por_genero(self, biblioteca) -> None:
        assert len(list(biblioteca.buscar_libros(genero="Distopía"))) == 1

    def test_buscar_por_isbn_exacto(self, biblioteca) -> None:
        assert len(list(biblioteca.buscar_libros(isbn=ISBN_CIEN))) == 1
        assert list(biblioteca.buscar_libros(isbn="978-0")) == []

    def test_buscar_sin_filtros_devuelve_todo(self, biblioteca) -> None:
        assert len(list(biblioteca.buscar_libros())) == 2

    def test_buscar_es_generador(self, biblioteca) -> None:
        gen = biblioteca.buscar_libros()
        assert iter(gen) is gen

    def test_cache_isbn_se_invalida(self, biblioteca, bibliotecario) -> None:
        biblioteca.registrar_usuario(bibliotecario)
        assert biblioteca.obtener_libro(ISBN_CIEN).titulo == "Cien años de soledad"
        biblioteca.eliminar_libro(ISBN_CIEN, solicitante=bibliotecario)
        with pytest.raises(LibroNoEncontradoError):
            biblioteca.obtener_libro(ISBN_CIEN)
        biblioteca.agregar_libro(
            Libro(ISBN_CIEN, "Título nuevo", "Autor", 2000, "G", 1)
        )
        assert biblioteca.obtener_libro(ISBN_CIEN).titulo == "Título nuevo"


class TestReportes:
    def test_mas_prestados(self, biblioteca, estudiante) -> None:
        biblioteca.prestar_libro(ISBN_CIEN, estudiante.usuario_id)
        biblioteca.devolver_libro(ISBN_CIEN, estudiante.usuario_id)
        biblioteca.prestar_libro(ISBN_CIEN, estudiante.usuario_id)
        top = biblioteca.reporte_libros_mas_prestados(2)
        assert top[0][0].isbn == ISBN_CIEN
        assert top[0][1] == 2

    def test_usuarios_con_deuda(
        self, biblioteca, estudiante, prestamo_atrasado
    ) -> None:
        # inyectamos un préstamo activo atrasado en la biblioteca
        biblioteca._prestamos.append(prestamo_atrasado)
        biblioteca._activos[("E-001", ISBN_CIEN)] = prestamo_atrasado
        deudas = biblioteca.usuarios_con_deuda()
        assert deudas == {"E-001": 2.00}  # 4 días × $0.50

    def test_usuarios_con_deuda_vacio(self, biblioteca) -> None:
        assert biblioteca.usuarios_con_deuda() == {}

    def test_historial_limite(self, biblioteca, estudiante) -> None:
        for _ in range(3):
            biblioteca.prestar_libro(ISBN_CIEN, estudiante.usuario_id)
            biblioteca.devolver_libro(ISBN_CIEN, estudiante.usuario_id)
        assert len(list(biblioteca.historial_prestamos(limite=2))) == 2
        assert len(list(biblioteca.historial_prestamos())) == 3

    def test_paginar_historial(self, biblioteca, estudiante) -> None:
        for _ in range(5):
            biblioteca.prestar_libro(ISBN_CIEN, estudiante.usuario_id)
            biblioteca.devolver_libro(ISBN_CIEN, estudiante.usuario_id)
        paginas = list(biblioteca.paginar_historial(tamano_pagina=2))
        assert [numero for numero, _ in paginas] == [1, 2, 3]
        assert [len(pagina) for _, pagina in paginas] == [2, 2, 1]  # última incompleta

    def test_paginar_es_lazy_sin_materializar_todo(
        self, biblioteca, estudiante
    ) -> None:
        for _ in range(4):
            biblioteca.prestar_libro(ISBN_CIEN, estudiante.usuario_id)
            biblioteca.devolver_libro(ISBN_CIEN, estudiante.usuario_id)
        generador = biblioteca.paginar_historial(tamano_pagina=3)
        primera = next(generador)
        assert primera[0] == 1 and len(primera[1]) == 3
        # el generador sigue vivo: hay una segunda página sin consumir
        segunda = next(generador)
        assert segunda[0] == 2 and len(segunda[1]) == 1

    def test_paginar_tamano_invalido(self, biblioteca) -> None:
        with pytest.raises(ValueError):
            next(biblioteca.paginar_historial(tamano_pagina=0))

    def test_resumen_inventario(self, biblioteca) -> None:
        inventario = biblioteca.resumen_inventario()
        assert len(inventario) == 2
        for fila in inventario:
            assert len(fila) == 4  # (pos, titulo, disp, total)
        assert [fila[0] for fila in inventario] == [0, 1]

    def test_generos(self, biblioteca) -> None:
        assert biblioteca.generos() == {"Novela", "Distopía"}

    def test_prestamos_por_genero(self, biblioteca, estudiante) -> None:
        biblioteca.prestar_libro(ISBN_1984, estudiante.usuario_id)
        assert biblioteca.prestamos_por_genero()["Distopía"] == 1

    def test_usuarios_con_prestamos_activos(self, biblioteca, estudiante) -> None:
        assert biblioteca.usuarios_con_prestamos_activos() == []
        biblioteca.prestar_libro(ISBN_CIEN, estudiante.usuario_id)
        assert biblioteca.usuarios_con_prestamos_activos() == [estudiante]

    def test_bibliotecarios(self, biblioteca, bibliotecario) -> None:
        biblioteca.registrar_usuario(bibliotecario)
        assert biblioteca.bibliotecarios() == [bibliotecario]


class TestMocks:
    def test_prestamo_registra_fecha_actual_con_mock(
        self, biblioteca, estudiante, monkeypatch
    ) -> None:
        """Mock con monkeypatch: verificamos que Prestamo usa ahora()."""
        from datetime import datetime

        momento = datetime(2026, 6, 1, 8, 0, tzinfo=prestamo_mod.ZONA_HORARIA)
        monkeypatch.setattr(prestamo_mod, "ahora", lambda: momento)
        prestamo = biblioteca.prestar_libro(ISBN_CIEN, estudiante.usuario_id)
        assert prestamo.fecha_prestamo == momento
