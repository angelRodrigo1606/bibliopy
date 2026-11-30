"""Modelo de libro del sistema de biblioteca.

Aplica encapsulamiento (atributos privados + ``@property``), métodos de
clase/estáticos, métodos especiales y type hints.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

_ISBN_PATTERN = re.compile(r"^(97[89][- ]?)?\d{1,5}[- ]?\d{1,7}[- ]?\d{1,7}[- ]?\d$")


class Libro:
    """Representa un libro del catálogo con control de ejemplares.

    Ejemplos de uso::

        >>> libro = Libro("978-0307474728", "Cien años de soledad",
        ...               "Gabriel García Márquez", 1967, "Novela", 3)
        >>> libro.esta_disponible
        True
        >>> libro.prestar_ejemplar()
        >>> libro.cantidad_disponible
        2
    """

    __slots__ = (
        "_isbn",
        "_titulo",
        "autor",
        "anio",
        "genero",
        "cantidad_total",
        "_cantidad_disponible",
        "_veces_prestado",
    )

    def __init__(
        self,
        isbn: str,
        titulo: str,
        autor: str,
        anio: int,
        genero: str,
        cantidad_total: int = 1,
    ) -> None:
        self._isbn: str = self._validar_isbn(isbn)
        self._titulo: str = titulo.strip()
        self.autor: str = autor.strip()
        self.anio: int = anio
        self.genero: str = genero.strip()
        self.cantidad_total: int = self._validar_cantidad(cantidad_total)
        self._cantidad_disponible: int = self.cantidad_total
        self._veces_prestado: int = 0

    # ------------------------------------------------------------------
    # Encapsulamiento: validación en los setters
    # ------------------------------------------------------------------

    @staticmethod
    def _validar_isbn(isbn: str) -> str:
        """Valida el formato de un ISBN-10 o ISBN-13 (con guiones opcionales)."""
        isbn_limpio = isbn.strip()
        if not isbn_limpio:
            raise ValueError("El ISBN no puede estar vacío")
        if not _ISBN_PATTERN.match(isbn_limpio):
            raise ValueError(f"ISBN con formato inválido: {isbn_limpio!r}")
        return isbn_limpio

    @staticmethod
    def _validar_cantidad(cantidad: int) -> int:
        """Valida que una cantidad de ejemplares sea positiva."""
        if not isinstance(cantidad, int) or cantidad < 1:
            raise ValueError(f"La cantidad de ejemplares debe ser >= 1, no {cantidad!r}")
        return cantidad

    @property
    def isbn(self) -> str:
        """ISBN del libro (identificador único del catálogo)."""
        return self._isbn

    @property
    def titulo(self) -> str:
        """Título del libro."""
        return self._titulo

    @titulo.setter
    def titulo(self, nuevo_titulo: str) -> None:
        if not nuevo_titulo.strip():
            raise ValueError("El título no puede estar vacío")
        self._titulo = nuevo_titulo.strip()

    @property
    def cantidad_disponible(self) -> int:
        """Ejemplares disponibles para préstamo."""
        return self._cantidad_disponible

    @cantidad_disponible.setter
    def cantidad_disponible(self, nueva_cantidad: int) -> None:
        """Setter protegido: nunca permite valores fuera de rango."""
        if nueva_cantidad < 0:
            raise ValueError(
                f"No puede haber ejemplares disponibles negativos ({nueva_cantidad})"
            )
        if nueva_cantidad > self.cantidad_total:
            raise ValueError(
                f"No puede haber más disponibles ({nueva_cantidad}) que totales "
                f"({self.cantidad_total})"
            )
        self._cantidad_disponible = nueva_cantidad

    @property
    def esta_disponible(self) -> bool:
        """``True`` si queda al menos un ejemplar disponible."""
        return self._cantidad_disponible > 0

    @property
    def veces_prestado(self) -> int:
        """Número total de veces que se prestó este libro (estadística)."""
        return self._veces_prestado

    # ------------------------------------------------------------------
    # Reglas de negocio
    # ------------------------------------------------------------------

    def prestar_ejemplar(self) -> None:
        """Descuenta un ejemplar disponible.

        Raises:
            ValueError: si ya no quedan ejemplares.
        """
        if not self.esta_disponible:
            raise ValueError(f"El libro {self._titulo!r} no tiene ejemplares disponibles")
        self._cantidad_disponible -= 1
        self._veces_prestado += 1

    def devolver_ejemplar(self) -> None:
        """Devuelve un ejemplar al inventario.

        Raises:
            ValueError: si se excede la cantidad total.
        """
        if self._cantidad_disponible >= self.cantidad_total:
            raise ValueError(
                f"El libro {self._titulo!r} ya tiene todos sus ejemplares en inventario"
            )
        self._cantidad_disponible += 1

    # ------------------------------------------------------------------
    # Métodos de clase / serialización
    # ------------------------------------------------------------------

    def a_dict(self) -> dict[str, object]:
        """Serializa el libro a un diccionario plano (para JSON)."""
        return {
            "isbn": self._isbn,
            "titulo": self._titulo,
            "autor": self.autor,
            "anio": self.anio,
            "genero": self.genero,
            "cantidad_total": self.cantidad_total,
            "cantidad_disponible": self._cantidad_disponible,
            "veces_prestado": self._veces_prestado,
        }

    @classmethod
    def desde_dict(cls, datos: dict[str, object]) -> "Libro":
        """Reconstruye un :class:`Libro` desde su diccionario serializado."""
        libro = cls(
            isbn=str(datos["isbn"]),
            titulo=str(datos["titulo"]),
            autor=str(datos["autor"]),
            anio=int(datos["anio"]),  # type: ignore[arg-type]
            genero=str(datos["genero"]),
            cantidad_total=int(datos["cantidad_total"]),  # type: ignore[arg-type]
        )
        libro._cantidad_disponible = int(datos.get("cantidad_disponible", libro.cantidad_total))  # type: ignore[arg-type]
        libro._veces_prestado = int(datos.get("veces_prestado", 0))  # type: ignore[arg-type]
        return libro

    # ------------------------------------------------------------------
    # Métodos especiales
    # ------------------------------------------------------------------

    def __str__(self) -> str:
        return f"{self._titulo} — {self.autor} ({self.anio}) [{self._isbn}]"

    def __repr__(self) -> str:
        return (
            f"Libro(isbn={self._isbn!r}, titulo={self._titulo!r}, "
            f"autor={self.autor!r}, anio={self.anio}, genero={self.genero!r}, "
            f"total={self.cantidad_total}, disp={self._cantidad_disponible})"
        )

    def __eq__(self, otro: object) -> bool:
        if not isinstance(otro, Libro):
            return NotImplemented
        return self._isbn == otro._isbn

    def __lt__(self, otro: "Libro") -> bool:
        """Orden alfabético por título (permale ``sorted()`` de catálogos)."""
        if not isinstance(otro, Libro):
            return NotImplemented
        return self._titulo.lower() < otro._titulo.lower()

    def __hash__(self) -> int:
        # Coherente con __eq__ (por ISBN): permite usar Libro en sets/dicts.
        return hash(self._isbn)


# Alias útil para estadísticas ligeras sin crear objetos completos.
@dataclass(frozen=True)
class ResumenLibro:
    """Registro ligero de un libro para reportes (inmutable)."""

    isbn: str
    titulo: str
    veces_prestado: int = 0
    genero: str = ""
