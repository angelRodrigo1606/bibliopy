"""Excepciones personalizadas del dominio de la biblioteca.

Todas heredan de :class:`BibliotecaError` para que el código cliente pueda
capturar cualquier error del sistema con una sola cláusula ``except``.

Ejemplo::

    try:
        biblioteca.prestar_libro(isbn, usuario_id)
    except BibliotecaError as err:
        print(f"Operación fallida: {err}")
"""

from __future__ import annotations


class BibliotecaError(Exception):
    """Excepción base para todos los errores del sistema de biblioteca."""

    def __init__(self, mensaje: str, *, codigo: str | None = None) -> None:
        super().__init__(mensaje)
        self.mensaje = mensaje
        self.codigo = codigo

    def __str__(self) -> str:  # pragma: no cover - trivial
        if self.codigo:
            return f"[{self.codigo}] {self.mensaje}"
        return self.mensaje


class LibroNoDisponibleError(BibliotecaError):
    """Se intentó prestar un libro sin ejemplares disponibles."""

    def __init__(self, isbn: str, titulo: str | None = None) -> None:
        detalle = f" — {titulo}" if titulo else ""
        super().__init__(
            f"No hay ejemplares disponibles del libro {isbn}{detalle}",
            codigo="LIB-001",
        )
        self.isbn = isbn


class LibroNoEncontradoError(BibliotecaError):
    """Se buscó un libro por un ISBN que no existe en el catálogo."""

    def __init__(self, isbn: str) -> None:
        super().__init__(f"No existe ningún libro con ISBN {isbn}", codigo="LIB-002")
        self.isbn = isbn


class UsuarioNoEncontradoError(BibliotecaError):
    """Se buscó un usuario por un ID que no está registrado."""

    def __init__(self, usuario_id: str) -> None:
        super().__init__(f"No existe ningún usuario con ID {usuario_id}", codigo="USR-001")
        self.usuario_id = usuario_id


class LimitePrestamosError(BibliotecaError):
    """El usuario alcanzó su máximo de libros prestados simultáneos."""

    def __init__(self, usuario_id: str, limite: int | float) -> None:
        super().__init__(
            f"El usuario {usuario_id} alcanzó su límite de {limite} libros prestados",
            codigo="USR-002",
        )
        self.usuario_id = usuario_id
        self.limite = limite


class PrestamoNoEncontradoError(BibliotecaError):
    """Se intentó devolver un préstamo que no existe o ya fue devuelto."""

    def __init__(self, isbn: str, usuario_id: str) -> None:
        super().__init__(
            f"No hay préstamo activo del libro {isbn} para el usuario {usuario_id}",
            codigo="PRE-001",
        )
        self.isbn = isbn
        self.usuario_id = usuario_id


class OperacionInvalidaError(BibliotecaError):
    """La operación viola una regla de negocio del sistema.

    Ejemplos: eliminar un libro con ejemplares prestados, registrar un
    ISBN duplicado o que un usuario no bibliotecario intente administrar
    el catálogo.
    """

    def __init__(self, mensaje: str) -> None:
        super().__init__(mensaje, codigo="OPR-001")


class PersistenciaError(BibliotecaError):
    """Fallo al guardar o cargar el estado desde archivos."""
