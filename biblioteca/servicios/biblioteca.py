"""Núcleo del sistema: el servicio :class:`Biblioteca`.

Aplica composición (la biblioteca *tiene* libros, usuarios y préstamos),
colecciones avanzadas (``Counter``, ``defaultdict``, ``deque``),
generadores, ``lru_cache`` y decoradores propios.
"""

from __future__ import annotations

import logging
from collections import Counter, defaultdict, deque
from collections.abc import Iterator
from functools import lru_cache
from itertools import islice
from typing import Any

from biblioteca.excepciones import (
    LibroNoDisponibleError,
    LibroNoEncontradoError,
    LimitePrestamosError,
    OperacionInvalidaError,
    PrestamoNoEncontradoError,
    UsuarioNoEncontradoError,
)
from biblioteca.modelos.libro import Libro
from biblioteca.modelos.prestamo import Prestamo
from biblioteca.modelos.usuario import Bibliotecario, Usuario
from biblioteca.utils import archivos
from biblioteca.utils.decoradores import log_operacion, validar_bibliotecario

logger = logging.getLogger("biblioteca")

#: Tamaño del historial completo de préstamos (deque acotada).
HISTORIAL_MAX = 10_000


class Biblioteca:
    """Servicio central: catálogo, socios, préstamos y reportes.

    Ejemplo::

        >>> biblio = Biblioteca()
        >>> biblio.agregar_libro(Libro("978-0307474728", "Cien años de soledad",
        ...     "Gabriel García Márquez", 1967, "Novela", 3))
        >>> biblio.registrar_usuario(Estudiante("E-001", "Ana", "ana@e.edu"))
        >>> biblio.prestar_libro("978-0307474728", "E-001")
    """

    def __init__(self, nombre: str = "Biblioteca Central") -> None:
        self.nombre: str = nombre
        # Composición: la Biblioteca TIENE libros, usuarios y préstamos.
        self._libros: dict[str, Libro] = {}
        self._usuarios: dict[str, Usuario] = {}
        #: Historial completo (incluye préstamos devueltos), acotado.
        self._prestamos: deque[Prestamo] = deque(maxlen=HISTORIAL_MAX)
        #: Préstamos activos: (usuario_id, isbn) → Prestamo.
        self._activos: dict[tuple[str, str], Prestamo] = {}
        #: Versión del catálogo: invalida la caché de búsquedas por ISBN.
        self._version_catalogo = 0

    # ------------------------------------------------------------------
    # Consultas básicas (propiedades)
    # ------------------------------------------------------------------

    @property
    def total_libros(self) -> int:
        """Número de títulos distintos en el catálogo."""
        return len(self._libros)

    @property
    def total_usuarios(self) -> int:
        """Número de usuarios registrados."""
        return len(self._usuarios)

    @property
    def prestamos_activos(self) -> int:
        """Número de préstamos sin devolver."""
        return len(self._activos)

    def __len__(self) -> int:
        """Cantidad de títulos del catálogo (permite ``len(biblioteca)``)."""
        return len(self._libros)

    def __contains__(self, isbn: object) -> bool:
        """Permite ``isbn in biblioteca``."""
        return isbn in self._libros

    def __iter__(self) -> Iterator[Libro]:
        """Iterar la biblioteca recorre sus libros ordenados por título."""
        return iter(sorted(self._libros.values()))

    # ------------------------------------------------------------------
    # Búsquedas
    # ------------------------------------------------------------------

    def obtener_libro(self, isbn: str) -> Libro:
        """Busca un libro exacto por ISBN (con caché para búsquedas frecuentes).

        Raises:
            LibroNoEncontradoError: si el ISBN no está en el catálogo.
        """
        libro = self._cache_isbn(self._version_catalogo, isbn)
        if libro is None:
            raise LibroNoEncontradoError(isbn)
        return libro

    @lru_cache(maxsize=256)
    def _cache_isbn(self, _version: int, isbn: str) -> Libro | None:
        """Búsqueda por ISBN cacheada; se invalida cuando cambia el catálogo
        (``_version`` forma parte de la clave de caché)."""
        return self._libros.get(isbn)

    def buscar_libros(
        self,
        titulo: str | None = None,
        autor: str | None = None,
        genero: str | None = None,
        isbn: str | None = None,
        solo_disponibles: bool = False,
    ) -> Iterator[Libro]:
        """Generador lazy de libros que cumplen **todos** los filtros dados.

        Los filtros de texto son coincidencias parciales e insensibles a
        mayúsculas; el ISBN debe ser exacto.

        Yields:
            Cada :class:`Libro` que coincide, sin materializar listas.
        """
        for libro in self._libros.values():
            if isbn and libro.isbn != isbn:
                continue
            if titulo and titulo.lower() not in libro.titulo.lower():
                continue
            if autor and autor.lower() not in libro.autor.lower():
                continue
            if genero and genero.lower() != libro.genero.lower():
                continue
            if solo_disponibles and not libro.esta_disponible:
                continue
            yield libro

    def obtener_usuario(self, usuario_id: str) -> Usuario:
        """Busca un usuario por su ID.

        Raises:
            UsuarioNoEncontradoError: si el ID no está registrado.
        """
        try:
            return self._usuarios[usuario_id]
        except KeyError as err:
            raise UsuarioNoEncontradoError(usuario_id) from err

    # ------------------------------------------------------------------
    # Administración del catálogo
    # ------------------------------------------------------------------

    @log_operacion
    def agregar_libro(self, libro: Libro) -> None:
        """Incorpora un libro al catálogo.

        Raises:
            OperacionInvalidaError: si el ISBN ya existe.
        """
        if libro.isbn in self._libros:
            raise OperacionInvalidaError(f"El ISBN {libro.isbn} ya está en el catálogo")
        self._libros[libro.isbn] = libro
        self._version_catalogo += 1  # invalida la caché de ISBN

    @log_operacion
    @validar_bibliotecario
    def eliminar_libro(self, isbn: str, solicitante: Usuario | None = None) -> None:
        """Retira un libro del catálogo (solo bibliotecarios).

        Raises:
            LibroNoEncontradoError: si el ISBN no existe.
            OperacionInvalidaError: si aún tiene ejemplares prestados.
            PermissionError: si quien solicita no es bibliotecario.
        """
        libro = self.obtener_libro(isbn)
        if libro.cantidad_disponible < libro.cantidad_total:
            raise OperacionInvalidaError(
                f"No se puede eliminar {libro.titulo!r}: tiene ejemplares prestados"
            )
        del self._libros[isbn]
        self._version_catalogo += 1

    @log_operacion
    def registrar_usuario(self, usuario: Usuario) -> None:
        """Registra un nuevo usuario en la biblioteca.

        Raises:
            OperacionInvalidaError: si el ID ya está registrado.
        """
        if usuario.usuario_id in self._usuarios:
            raise OperacionInvalidaError(
                f"El ID {usuario.usuario_id} ya está registrado"
            )
        self._usuarios[usuario.usuario_id] = usuario

    @log_operacion
    def eliminar_usuario(self, usuario_id: str, solicitante: Usuario | None = None) -> None:
        """Da de baja a un usuario (solo bibliotecarios y sin préstamos activos).

        Raises:
            UsuarioNoEncontradoError: si el ID no existe.
            OperacionInvalidaError: si el usuario tiene préstamos activos.
        """
        usuario = self.obtener_usuario(usuario_id)
        activos = [isbn for isbn in usuario.libros_prestados]
        if activos:
            raise OperacionInvalidaError(
                f"El usuario {usuario_id} tiene {len(activos)} préstamo(s) activo(s)"
            )
        del self._usuarios[usuario_id]

    # ------------------------------------------------------------------
    # Préstamos
    # ------------------------------------------------------------------

    @log_operacion
    def prestar_libro(self, isbn: str, usuario_id: str) -> Prestamo:
        """Registra el préstamo de un ejemplar a un usuario.

        Raises:
            LibroNoEncontradoError: ISBN inexistente.
            UsuarioNoEncontradoError: ID inexistente.
            LibroNoDisponibleError: sin ejemplares disponibles.
            OperacionInvalidaError: el usuario ya tiene prestado ese mismo título.
            LimitePrestamosError: excede el máximo de su rol.
        """
        libro = self.obtener_libro(isbn)
        usuario = self.obtener_usuario(usuario_id)

        if not libro.esta_disponible:
            raise LibroNoDisponibleError(isbn, libro.titulo)

        clave = (usuario_id, isbn)
        if clave in self._activos:
            raise OperacionInvalidaError(
                f"El usuario {usuario_id} ya tiene prestado {libro.titulo!r}"
            )

        if not usuario.puede_prestar(len(usuario.libros_prestados)):
            raise LimitePrestamosError(usuario_id, usuario.limite_prestamos)

        prestamo = Prestamo(isbn, usuario_id)
        libro.prestar_ejemplar()
        usuario.libros_prestados.append(isbn)
        self._prestamos.append(prestamo)
        self._activos[clave] = prestamo
        return prestamo

    @log_operacion
    def devolver_libro(
        self, isbn: str, usuario_id: str, fecha: Any | None = None
    ) -> Prestamo:
        """Registra la devolución de un ejemplar y calcula multa si aplica.

        Raises:
            LibroNoEncontradoError: ISBN inexistente.
            UsuarioNoEncontradoError: ID inexistente.
            PrestamoNoEncontradoError: no hay préstamo activo de ese libro
                para ese usuario.
        """
        libro = self.obtener_libro(isbn)
        usuario = self.obtener_usuario(usuario_id)

        clave = (usuario_id, isbn)
        prestamo = self._activos.get(clave)
        if prestamo is None:
            raise PrestamoNoEncontradoError(isbn, usuario_id)

        prestamo.registrar_devolucion(fecha)
        libro.devolver_ejemplar()
        # deque.remove es O(n) pero n ≤ límite de préstamos del usuario.
        usuario.libros_prestados.remove(isbn)
        del self._activos[clave]
        return prestamo

    # ------------------------------------------------------------------
    # Historial y reportes
    # ------------------------------------------------------------------

    def historial_prestamos(self, limite: int | None = None) -> Iterator[Prestamo]:
        """Generador lazy sobre el historial completo de préstamos.

        Args:
            limite: si se da, solo produce los primeros ``limite`` registros.

        Yields:
            Cada :class:`Prestamo` del historial, del más antiguo al más reciente.
        """
        fuente: Iterator[Prestamo] = iter(self._prestamos)
        if limite is not None:
            fuente = islice(fuente, limite)
        yield from fuente

    def paginar_historial(
        self, tamano_pagina: int = 20
    ) -> Iterator[tuple[int, tuple[Prestamo, ...]]]:
        """Generador lazy que produce el historial en páginas numeradas.

        Nunca materializa el historial completo: cada página se construye
        bajo demanda con ``islice`` (nivel intermedio-alto).

        Args:
            tamano_pagina: préstamos por página (>= 1).

        Yields:
            Tuplas ``(numero_pagina, prestamos_de_la_pagina)``.
        """
        if tamano_pagina < 1:
            raise ValueError("El tamaño de página debe ser >= 1")
        fuente: Iterator[Prestamo] = iter(self._prestamos)
        numero = 0
        # Desempaquetado avanzado: _ sentinel para detectar el fin del iterador.
        while True:
            pagina = tuple(islice(fuente, tamano_pagina))
            if not pagina:
                break
            numero += 1
            yield numero, pagina

    def reporte_libros_mas_prestados(self, n: int = 5) -> list[tuple[Libro, int]]:
        """Top-n de libros más prestados usando :class:`~collections.Counter`."""
        conteo_isbn: Counter[str] = Counter(p.libro_isbn for p in self._prestamos)
        return [
            (self._libros[isbn], veces)
            for isbn, veces in conteo_isbn.most_common(n)
            if isbn in self._libros
        ]

    def usuarios_con_deuda(self) -> dict[str, float]:
        """Deuda por multas de atraso, agrupada por usuario.

        Returns:
            Diccionario ``{usuario_id: deuda_total}`` — solo usuarios con
            préstamos activos atrasados.
        """
        # defaultdict agrupa los préstamos atrasados por usuario…
        acumulado: defaultdict[str, float] = defaultdict(float)
        for prestamo in self._activos.values():
            if prestamo.esta_activo and prestamo.esta_atrasado:
                acumulado[prestamo.usuario_id] += prestamo.multa
        # …y una dict-comprehension produce el resultado final.
        return {usuario_id: round(deuda, 2) for usuario_id, deuda in acumulado.items()}

    def prestamos_por_genero(self) -> dict[str, int]:
        """Número de préstamos por género (``defaultdict``)."""
        conteo: defaultdict[str, int] = defaultdict(int)
        for prestamo in self._prestamos:
            libro = self._libros.get(prestamo.libro_isbn)
            if libro is not None:
                conteo[libro.genero] += 1
        return dict(conteo)

    def generos(self) -> set[str]:
        """Set-comprehension con los géneros únicos del catálogo."""
        return {libro.genero for libro in self._libros.values()}

    def libros_disponibles(self) -> list[Libro]:
        """List-comprehension de libros con al menos un ejemplar libre."""
        return [libro for libro in self._libros.values() if libro.esta_disponible]

    def usuarios_con_prestamos_activos(self) -> list[Usuario]:
        """List-comprehension de usuarios que tienen libros ahora mismo."""
        return [u for u in self._usuarios.values() if len(u.libros_prestados) > 0]

    def resumen_inventario(self) -> list[tuple[int, str, int, int]]:
        """Inventario con numeración (``enumerate``) y columnas (``zip``).

        Returns:
            Lista de tuplas ``(posición, título, disponibles, totales)``.
        """
        return [
            (pos, *datos)
            for pos, datos in enumerate(
                zip(
                    (libro.titulo for libro in sorted(self._libros.values())),
                    (libro.cantidad_disponible for libro in sorted(self._libros.values())),
                    (libro.cantidad_total for libro in sorted(self._libros.values())),
                )
            )
        ]

    def bibliotecarios(self) -> list[Bibliotecario]:
        """Usuarios con rol bibliotecario (permuta por tipo)."""
        return [u for u in self._usuarios.values() if isinstance(u, Bibliotecario)]

    # ------------------------------------------------------------------
    # Persistencia (delega en biblioteca.utils.archivos)
    # ------------------------------------------------------------------

    def guardar_estado(self, ruta: str) -> None:
        """Guarda el estado completo del sistema en un archivo JSON."""
        archivos.guardar_estado(self, ruta)

    @classmethod
    def cargar_estado(cls, ruta: str) -> "Biblioteca":
        """Reconstruye la biblioteca desde un archivo JSON previo.

        Example:
            ``biblioteca = Biblioteca.cargar_estado("estado.json")``
        """
        return archivos.cargar_estado(ruta)

    def exportar_reporte_csv(self, ruta: str, *, incluir_prestamos: bool = True) -> None:
        """Exporta inventario e historial de préstamos a archivos CSV."""
        archivos.exportar_reporte_csv(self, ruta, incluir_prestamos=incluir_prestamos)

    def __str__(self) -> str:
        return (
            f"{self.nombre}: {self.total_libros} títulos, "
            f"{self.total_usuarios} usuarios, {self.prestamos_activos} préstamos activos"
        )

    def __repr__(self) -> str:
        return f"Biblioteca(nombre={self.nombre!r}, libros={len(self._libros)})"
