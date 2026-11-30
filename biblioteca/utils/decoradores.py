"""Decoradores propios del sistema de biblioteca.

Incluye registro de operaciones (log), control de acceso por tipo de
usuario y medición de tiempos.
"""

from __future__ import annotations

import functools
import logging
import time
from collections.abc import Callable
from typing import Any, TypeVar

from biblioteca.modelos.usuario import Bibliotecario, Usuario

logger = logging.getLogger("biblioteca")

F = TypeVar("F", bound=Callable[..., Any])


def log_operacion(func: F) -> F:
    """Registra nombre, argumentos y duración de la operación decorada.

    Ejemplo::

        @log_operacion
        def prestar_libro(self, isbn, usuario_id): ...
        # → INFO: ▶ prestar_libro(isbn=..., usuario_id=...) … ✔ 0.4ms
    """

    @functools.wraps(func)
    def wrapper(*args: Any, **kwargs: Any) -> Any:
        # self es args[0]; formateamos el resto de forma compacta.
        firma = ", ".join([repr(a) for a in args[1:]] + [f"{k}={v!r}" for k, v in kwargs.items()])
        logger.info("▶ %s(%s)", func.__name__, firma)
        inicio = time.perf_counter()
        try:
            resultado = func(*args, **kwargs)
        except Exception as err:
            logger.warning("✖ %s falló: %s: %s", func.__name__, type(err).__name__, err)
            raise
        duracion_ms = (time.perf_counter() - inicio) * 1000
        logger.info("✔ %s completada en %.2fms", func.__name__, duracion_ms)
        return resultado

    return wrapper  # type: ignore[return-value]


def validar_bibliotecario(func: F) -> F:
    """Permite ejecutar la operación solo si el usuario es bibliotecario.

    La función decorada debe recibir como primer argumento posicional
    (después de ``self``) al :class:`Usuario` que intenta operar.

    Raises:
        PermissionError: si el usuario no es :class:`Bibliotecario`.
    """

    @functools.wraps(func)
    def wrapper(*args: Any, **kwargs: Any) -> Any:
        # Busca el usuario en args y kwargs (self es args[0]).
        candidato: Any = None
        for valor in (*args, *kwargs.values()):
            if isinstance(valor, Usuario):
                candidato = valor
                break
        if not isinstance(candidato, Bibliotecario):
            nombre = getattr(candidato, "nombre", "desconocido")
            raise PermissionError(
                f"{nombre!r} no tiene permisos: solo un bibliotecario puede "
                f"realizar '{func.__name__}'"
            )
        return func(*args, **kwargs)

    return wrapper  # type: ignore[return-value]


def medir_tiempo(func: F) -> F:
    """Mide e imprime el tiempo de ejecución (útil para búsquedas frecuentes)."""

    @functools.wraps(func)
    def wrapper(*args: Any, **kwargs: Any) -> Any:
        inicio = time.perf_counter()
        try:
            return func(*args, **kwargs)
        finally:
            duracion_ms = (time.perf_counter() - inicio) * 1000
            logger.debug("⏱ %s tomó %.3fms", func.__name__, duracion_ms)

    return wrapper  # type: ignore[return-value]
