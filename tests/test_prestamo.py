"""Tests del modelo Prestamo (atrasos y multas)."""

from __future__ import annotations

from datetime import timedelta

import pytest

import biblioteca.modelos.prestamo as prestamo_mod
from biblioteca.modelos.prestamo import (
    DIAS_PRESTAMO_DEFECTO,
    MULTA_POR_DIA,
    Prestamo,
)


class TestCreacion:
    def test_fechas_por_defecto(self, fecha_fija) -> None:
        prestamo = Prestamo("978-0307474728", "E-001")
        assert prestamo.fecha_prestamo == fecha_fija
        esperada = fecha_fija + timedelta(days=DIAS_PRESTAMO_DEFECTO)
        assert prestamo.fecha_devolucion_esperada == esperada

    def test_fecha_naive_se_vuelve_consciente(self) -> None:
        import datetime as dt

        naive = dt.datetime(2026, 1, 1, 10, 0)
        prestamo = Prestamo("978-0307474728", "E-001", fecha_prestamo=naive)
        assert prestamo.fecha_prestamo.tzinfo is not None

    def test_dias_prestamo_personalizados(self, fecha_fija) -> None:
        prestamo = Prestamo("978-0307474728", "E-001", dias_prestamo=7)
        assert prestamo.fecha_devolucion_esperada == fecha_fija + timedelta(days=7)


class TestEstado:
    def test_activo_al_crearse(self, fecha_fija) -> None:
        prestamo = Prestamo("978-0307474728", "E-001")
        assert prestamo.esta_activo

    def test_registrar_devolucion(self, fecha_fija) -> None:
        prestamo = Prestamo("978-0307474728", "E-001")
        prestamo.registrar_devolucion()
        assert not prestamo.esta_activo
        assert prestamo.fecha_devolucion_real == fecha_fija

    def test_devolucion_doble_es_idempotente(self, fecha_fija) -> None:
        prestamo = Prestamo("978-0307474728", "E-001")
        prestamo.registrar_devolucion(fecha_fija)
        prestamo.registrar_devolucion(fecha_fija + timedelta(days=5))
        assert prestamo.fecha_devolucion_real == fecha_fija


class TestAtrasosYMultas:
    def test_sin_atraso_dentro_del_plazo(self, fecha_fija) -> None:
        prestamo = Prestamo("978-0307474728", "E-001")
        assert not prestamo.esta_atrasado
        assert prestamo.multa == 0.0

    @pytest.mark.parametrize("dias_atraso, multa_esperada", [(1, 0.50), (4, 2.00), (10, 5.00)])
    def test_atraso_activo_genera_multa(self, fecha_fija, dias_atraso, multa_esperada) -> None:
        prestamo = Prestamo("978-0307474728", "E-001")
        # Avanzamos el "ahora" hasta pasados los días de atraso
        prestamo_mod.ahora = lambda: fecha_fija + timedelta(days=DIAS_PRESTAMO_DEFECTO + dias_atraso)
        try:
            assert prestamo.esta_activo
            assert prestamo.dias_atraso == dias_atraso
            assert prestamo.multa == pytest.approx(multa_esperada)
        finally:
            # restaurar el lambda de fecha_fija (el fixture lo hará al salir,
            # pero mantenemos consistencia dentro del test)
            prestamo_mod.ahora = lambda: fecha_fija

    def test_devolucion_exacta_en_fecha_esperada(self, fecha_fija) -> None:
        prestamo = Prestamo("978-0307474728", "E-001")
        prestamo.registrar_devolucion(
            fecha_fija + timedelta(days=DIAS_PRESTAMO_DEFECTO)
        )
        assert prestamo.dias_atraso == 0
        assert prestamo.multa == 0.0

    def test_constante_multa(self) -> None:
        assert MULTA_POR_DIA == 0.50


class TestSerializacion:
    def test_round_trip_activo(self, fecha_fija) -> None:
        prestamo = Prestamo("978-0307474728", "E-001")
        restaurado = Prestamo.desde_dict(prestamo.a_dict())
        assert restaurado == prestamo
        assert restaurado.fecha_devolucion_esperada == prestamo.fecha_devolucion_esperada
        assert restaurado.esta_activo

    def test_round_trip_devuelto(self, fecha_fija) -> None:
        prestamo = Prestamo("978-0307474728", "E-001")
        prestamo.registrar_devolucion(fecha_fija + timedelta(days=2))
        restaurado = Prestamo.desde_dict(prestamo.a_dict())
        assert restaurado.fecha_devolucion_real == prestamo.fecha_devolucion_real
        assert not restaurado.esta_activo


class TestGeneradorVencidos:
    def test_filtra_solo_atrasados_activos(self, fecha_fija, prestamo_atrasado: Prestamo) -> None:
        al_dia = Prestamo("978-0451524935", "E-002")
        vencidos = list(prestamo_mod.generar_prestamos_vencidos([al_dia, prestamo_atrasado]))
        assert prestamo_atrasado in vencidos
        assert al_dia not in vencidos

    def test_es_generador_lazy(self, fecha_fija) -> None:
        resultado = prestamo_mod.generar_prestamos_vencidos([])
        assert iter(resultado) is resultado  # es un iterador, no una lista
