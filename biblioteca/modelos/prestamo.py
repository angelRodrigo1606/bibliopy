"""Modelo de préstamo: fechas, atrasos y multas.

Usa :mod:`datetime` con zona horaria local y :mod:`zoneinfo` para cálculos
de atraso robustos.
"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

from biblioteca.modelos.usuario import Usuario

#: Multa en dólares por cada día de atraso.
MULTA_POR_DIA: float = 0.50

#: Días de préstamo por defecto antes de considerarse atrasado.
DIAS_PRESTAMO_DEFECTO: int = 14

#: Horario local del sistema (UTC-5 como ejemplo, configurable).
ZONA_HORARIA = timezone(timedelta(hours=-5))


def ahora() -> datetime:
    """Fecha y hora actual consciente de zona horaria (helper inyectable en tests)."""
    return datetime.now(ZONA_HORARIA)


class Prestamo:
    """Un préstamo de un libro a un usuario.

    Ejemplos::

        >>> prestamo = Prestamo("978-0307474728", "E-001")
        >>> prestamo.esta_activo
        True
        >>> prestamo.esta_atrasado
        False
    """

    __slots__ = (
        "libro_isbn",
        "usuario_id",
        "fecha_prestamo",
        "fecha_devolucion_esperada",
        "_fecha_devolucion_real",
    )

    def __init__(
        self,
        libro_isbn: str,
        usuario_id: str,
        fecha_prestamo: datetime | None = None,
        dias_prestamo: int = DIAS_PRESTAMO_DEFECTO,
    ) -> None:
        self.libro_isbn: str = libro_isbn
        self.usuario_id: str = usuario_id
        self.fecha_prestamo: datetime = fecha_prestamo or ahora()
        if self.fecha_prestamo.tzinfo is None:  # fechas naive → aware
            self.fecha_prestamo = self.fecha_prestamo.replace(tzinfo=ZONA_HORARIA)
        self.fecha_devolucion_esperada: datetime = (
            self.fecha_prestamo + timedelta(days=dias_prestamo)
        )
        self._fecha_devolucion_real: datetime | None = None

    # ------------------------------------------------------------------
    # Estado del préstamo
    # ------------------------------------------------------------------

    @property
    def fecha_devolucion_real(self) -> datetime | None:
        """Fecha en que el libro fue devuelto (``None`` si sigue activo)."""
        return self._fecha_devolucion_real

    @fecha_devolucion_real.setter
    def fecha_devolucion_real(self, fecha: datetime) -> None:
        """Registra la devolución real (idempotente: ignora devoluciones dobles)."""
        if fecha.tzinfo is None:
            fecha = fecha.replace(tzinfo=ZONA_HORARIA)
        if self._fecha_devolucion_real is None:
            self._fecha_devolucion_real = fecha

    @property
    def esta_activo(self) -> bool:
        """``True`` mientras el libro no haya sido devuelto."""
        return self._fecha_devolucion_real is None

    def registrar_devolucion(self, fecha: datetime | None = None) -> None:
        """Marca el préstamo como devuelto.

        Args:
            fecha: fecha de devolución; por defecto, ahora.
        """
        self.fecha_devolucion_real = fecha or ahora()

    # ------------------------------------------------------------------
    # Atrasos y multas
    # ------------------------------------------------------------------

    @property
    def dias_atraso(self) -> int:
        """Días de atraso: 0 si se devolvió a tiempo o sigue dentro del plazo."""
        referencia = self._fecha_devolucion_real or ahora()
        exceso = referencia - self.fecha_devolucion_esperada
        # max(0, ...) → sin atraso no debe devolver negativos
        return max(0, exceso.days)

    @property
    def esta_atrasado(self) -> bool:
        """``True`` si la devolución superó la fecha esperada."""
        return self.dias_atraso > 0

    @property
    def multa(self) -> float:
        """Multa por atraso: :data:`MULTA_POR_DIA` por día de retraso."""
        return round(self.dias_atraso * MULTA_POR_DIA, 2)

    # ------------------------------------------------------------------
    # Serialización
    # ------------------------------------------------------------------

    def a_dict(self) -> dict[str, object]:
        """Serializa el préstamo a un diccionario plano (ISO 8601 en fechas)."""
        return {
            "libro_isbn": self.libro_isbn,
            "usuario_id": self.usuario_id,
            "fecha_prestamo": self.fecha_prestamo.isoformat(),
            "fecha_devolucion_esperada": self.fecha_devolucion_esperada.isoformat(),
            "fecha_devolucion_real": (
                self._fecha_devolucion_real.isoformat()
                if self._fecha_devolucion_real
                else None
            ),
        }

    @classmethod
    def desde_dict(cls, datos: dict[str, object]) -> "Prestamo":
        """Reconstruye un :class:`Prestamo` desde su diccionario serializado."""
        prestamo = cls(
            libro_isbn=str(datos["libro_isbn"]),
            usuario_id=str(datos["usuario_id"]),
            fecha_prestamo=datetime.fromisoformat(str(datos["fecha_prestamo"])),
        )
        # La fecha esperada viene serializada; restaurarla tal cual.
        prestamo.fecha_devolucion_esperada = datetime.fromisoformat(
            str(datos["fecha_devolucion_esperada"])
        )
        if datos.get("fecha_devolucion_real"):
            prestamo._fecha_devolucion_real = datetime.fromisoformat(
                str(datos["fecha_devolucion_real"])
            )
        return prestamo

    # ------------------------------------------------------------------
    # Métodos especiales
    # ------------------------------------------------------------------

    def __str__(self) -> str:
        estado = "activo" if self.esta_activo else "devuelto"
        if self.esta_activo and self.esta_atrasado:
            estado += f" — ATRASADO {self.dias_atraso}d (multa ${self.multa:.2f})"
        return (
            f"Prestamo {self.libro_isbn} → {self.usuario_id} "
            f"[{estado}] vence {self.fecha_devolucion_esperada:%Y-%m-%d}"
        )

    def __repr__(self) -> str:
        return (
            f"Prestamo(libro_isbn={self.libro_isbn!r}, "
            f"usuario_id={self.usuario_id!r}, "
            f"fecha_prestamo={self.fecha_prestamo!r})"
        )

    def __eq__(self, otro: object) -> bool:
        if not isinstance(otro, Prestamo):
            return NotImplemented
        return (
            self.libro_isbn == otro.libro_isbn
            and self.usuario_id == otro.usuario_id
            and self.fecha_prestamo == otro.fecha_prestamo
        )

    def __hash__(self) -> int:
        return hash((self.libro_isbn, self.usuario_id, self.fecha_prestamo))


def generar_prestamos_vencidos(
    prestamos: list[Prestamo] | tuple[Prestamo, ...],
) -> "Prestamo":
    """Generador: produce solo los préstamos activos y atrasados (lazy).

    Yields:
        Cada :class:`Prestamo` atrasado, sin materializar listas intermedias.
    """
    yield from (p for p in prestamos if p.esta_activo and p.esta_atrasado)
