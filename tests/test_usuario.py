"""Tests del modelo Usuario (herencia y polimorfismo)."""

from __future__ import annotations

import math

import pytest

from biblioteca.modelos.usuario import (
    Bibliotecario,
    Estudiante,
    Profesor,
    Usuario,
)


class TestHerencia:
    def test_usuario_base_es_abstracta(self) -> None:
        with pytest.raises(TypeError):
            Usuario("U-1", "Fantasma", "f@x.com")  # type: ignore[abstract]

    @pytest.mark.parametrize(
        "clase, limite",
        [
            (Estudiante, 3),
            (Profesor, 5),
            (Bibliotecario, math.inf),
        ],
    )
    def test_limites_por_rol(self, clase: type[Usuario], limite: float) -> None:
        usuario = clase("X-1", "Nombre", "x@y.com")
        assert usuario.limite_prestamos == limite


class TestPolimorfismo:
    def test_puede_prestar_estudiante(self, estudiante: Estudiante) -> None:
        assert estudiante.puede_prestar(2)
        assert not estudiante.puede_prestar(3)

    def test_puede_prestar_profesor(self, profesor: Profesor) -> None:
        assert profesor.puede_prestar(4)
        assert not profesor.puede_prestar(5)

    def test_bibliotecario_sin_limite(self, bibliotecario: Bibliotecario) -> None:
        assert bibliotecario.puede_prestar(10_000)

    def test_solo_bibliotecario_administra(self, estudiante, profesor, bibliotecario) -> None:
        assert not estudiante.puede_administrar_libros
        assert not profesor.puede_administrar_libros
        assert bibliotecario.puede_administrar_libros


class TestValidaciones:
    @pytest.mark.parametrize(
        "email",
        ["ana@escuela.edu", "nombre.apellido+tag@sub.dominio.com", "a_b@x.io"],
    )
    def test_emails_validos(self, email: str) -> None:
        assert Usuario.validar_email(email)
        Estudiante("E-9", "X", email)  # no lanza

    @pytest.mark.parametrize(
        "email",
        ["sin-arroba", "@dominio.com", "a@", "a b@c.com", ""],
    )
    def test_emails_invalidos_lanzan_error(self, email: str) -> None:
        with pytest.raises(ValueError):
            Estudiante("E-9", "X", email)

    def test_email_se_normaliza_a_minusculas(self, estudiante: Estudiante) -> None:
        assert estudiante.email == "ana@escuela.edu"

    def test_id_vacio_rechazado(self) -> None:
        with pytest.raises(ValueError):
            Estudiante("  ", "X", "x@y.com")

    def test_setter_nombre_vacio(self, estudiante: Estudiante) -> None:
        with pytest.raises(ValueError):
            estudiante.nombre = " "

    def test_usuario_id_inmutable_como_property(self, estudiante: Estudiante) -> None:
        assert estudiante.usuario_id == "E-001"
        with pytest.raises(AttributeError):
            estudiante.usuario_id = "E-999"  # type: ignore[misc]


class TestMetodosEspeciales:
    def test_eq_por_id(self, estudiante: Estudiante) -> None:
        otro = Estudiante("E-001", "Otra persona", "otra@e.edu")
        assert estudiante == otro

    def test_hash_coherente(self, estudiante: Estudiante) -> None:
        otro = Estudiante("E-001", "Otra", "o@e.edu")
        assert len({estudiante, otro}) == 1

    def test_str_contiene_rol_y_nombre(self, estudiante: Estudiante) -> None:
        s = str(estudiante)
        assert "Estudiante" in s and "Ana Torres" in s

    def test_libros_prestados_es_deque(self, estudiante: Estudiante) -> None:
        estudiante.libros_prestados.append("978-0307474728")
        assert list(estudiante.libros_prestados) == ["978-0307474728"]


class TestSerializacion:
    @pytest.mark.parametrize(
        "usuario",
        ["estudiante", "profesor", "bibliotecario"],
    )
    def test_round_trip_reconstruye_subclase(self, usuario: str, request: pytest.FixtureRequest) -> None:
        instancia: Usuario = request.getfixturevalue(usuario)
        restaurado = Usuario.desde_dict(instancia.a_dict())
        assert type(restaurado) is type(instancia)
        assert restaurado == instancia

    def test_tipo_desconocido_lanza_error(self) -> None:
        with pytest.raises(ValueError):
            Usuario.desde_dict(
                {"tipo": "alien", "usuario_id": "X", "nombre": "X", "email": "x@y.com"}
            )
