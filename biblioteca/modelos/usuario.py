"""Modelo de usuario con herencia y polimorfismo.

``Usuario`` es abstracta; ``Estudiante``, ``Profesor`` y ``Bibliotecario``
implementan límites de préstamo distintos (polimorfismo de atributo).
"""

from __future__ import annotations

import math
import re
from abc import ABC, abstractmethod
from collections import deque

_EMAIL_PATTERN = re.compile(r"^[\w.+-]+@[\w-]+(\.[\w-]+)+$")


class Usuario(ABC):
    """Usuario base de la biblioteca.

    Ejemplos::

        >>> estudiante = Estudiante("E-001", "Ana Torres", "ana@escuela.edu")
        >>> estudiante.limite_prestamos
        3
        >>> estudiante.puede_prestar(2)
        True
    """

    def __init__(self, usuario_id: str, nombre: str, email: str) -> None:
        self._usuario_id: str = self._validar_id(usuario_id)
        self._nombre: str = nombre.strip()
        self.email: str = email  # pasa por la property (validación)
        #: Historial ordenado de ISBNs prestados (deque con tamaño acotado).
        self.libros_prestados: deque[str] = deque(maxlen=100)

    # ------------------------------------------------------------------
    # Validaciones de clase
    # ------------------------------------------------------------------

    @staticmethod
    def _validar_id(usuario_id: str) -> str:
        if not usuario_id.strip():
            raise ValueError("El ID de usuario no puede estar vacío")
        return usuario_id.strip()

    @staticmethod
    def validar_email(email: str) -> bool:
        """Valida el formato de un correo electrónico (regex simple).

        Returns:
            ``True`` si el email tiene un formato válido.
        """
        return bool(_EMAIL_PATTERN.match(email.strip()))

    # ------------------------------------------------------------------
    # Encapsulamiento con @property
    # ------------------------------------------------------------------

    @property
    def usuario_id(self) -> str:
        """Identificador único del usuario (inmutable tras la creación)."""
        return self._usuario_id

    @property
    def nombre(self) -> str:
        """Nombre completo del usuario."""
        return self._nombre

    @nombre.setter
    def nombre(self, nuevo_nombre: str) -> None:
        if not nuevo_nombre.strip():
            raise ValueError("El nombre no puede estar vacío")
        self._nombre = nuevo_nombre.strip()

    @property
    def email(self) -> str:
        """Correo electrónico del usuario (validado al asignarse)."""
        return self._email

    @email.setter
    def email(self, nuevo_email: str) -> None:
        if not self.validar_email(nuevo_email):
            raise ValueError(f"Email inválido: {nuevo_email!r}")
        self._email = nuevo_email.strip().lower()

    # ------------------------------------------------------------------
    # Comportamiento polimórfico
    # ------------------------------------------------------------------

    @property
    @abstractmethod
    def limite_prestamos(self) -> int | float:
        """Máximo de libros prestados simultáneamente según el rol.

        Cada subclase debe implementarlo con su propio límite
        (polimorfismo de interfaz).
        """
        raise NotImplementedError

    def puede_prestar(self, cantidad_actual: int) -> bool:
        """Indica si el usuario aún puede tomar prestado otro libro.

        Args:
            cantidad_actual: libros que el usuario tiene ahora mismo.

        El bibliotecario no tiene límite, por lo que siempre puede prestar.
        """
        limite = self.limite_prestamos
        if isinstance(limite, float) and math.isinf(limite):
            return True
        return cantidad_actual < limite

    @property
    def puede_administrar_libros(self) -> bool:
        """Solo el bibliotecario puede agregar/eliminar libros del catálogo."""
        return False

    # ------------------------------------------------------------------
    # Serialización
    # ------------------------------------------------------------------

    def a_dict(self) -> dict[str, object]:
        """Serializa el usuario a un diccionario plano (para JSON)."""
        return {
            "tipo": type(self).__name__.lower(),
            "usuario_id": self._usuario_id,
            "nombre": self._nombre,
            "email": self._email,
            "libros_prestados": list(self.libros_prestados),
        }

    @classmethod
    def desde_dict(cls, datos: dict[str, object]) -> "Usuario":
        """Reconstruye la subclase correcta según el campo ``tipo``.

        Es un *factory* polimórfico: ``Usuario.desde_dict({...tipo='estudiante'})``
        devuelve un :class:`Estudiante`.
        """
        tipo = str(datos.get("tipo", "")).lower()
        subclases: dict[str, type[Usuario]] = {
            "estudiante": Estudiante,
            "profesor": Profesor,
            "bibliotecario": Bibliotecario,
        }
        clase = subclases.get(tipo)
        if clase is None:
            raise ValueError(f"Tipo de usuario desconocido: {tipo!r}")
        usuario = clase(
            usuario_id=str(datos["usuario_id"]),
            nombre=str(datos["nombre"]),
            email=str(datos["email"]),
        )
        usuario.libros_prestados.extend(str(x) for x in datos.get("libros_prestados", []))  # type: ignore[arg-type]
        return usuario

    # ------------------------------------------------------------------
    # Métodos especiales
    # ------------------------------------------------------------------

    def __str__(self) -> str:
        return f"{type(self).__name__} {self._nombre} [{self._usuario_id}]"

    def __repr__(self) -> str:
        return (
            f"{type(self).__name__}(usuario_id={self._usuario_id!r}, "
            f"nombre={self._nombre!r}, email={self._email!r})"
        )

    def __eq__(self, otro: object) -> bool:
        if not isinstance(otro, Usuario):
            return NotImplemented
        return self._usuario_id == otro._usuario_id

    def __hash__(self) -> int:
        return hash(self._usuario_id)


class Estudiante(Usuario):
    """Estudiante: máximo 3 libros prestados simultáneamente."""

    @property
    def limite_prestamos(self) -> int:
        return 3


class Profesor(Usuario):
    """Profesor: máximo 5 libros prestados simultáneamente."""

    @property
    def limite_prestamos(self) -> int:
        return 5


class Bibliotecario(Usuario):
    """Bibliotecario: sin límite de préstamos y administra el catálogo."""

    @property
    def limite_prestamos(self) -> float:
        return math.inf

    @property
    def puede_administrar_libros(self) -> bool:  # override polimórfico
        return True
