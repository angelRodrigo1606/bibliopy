"""Persistencia del estado de la biblioteca: JSON y CSV.

Usa :mod:`pathlib` para rutas, ``raise from`` para encadenar errores de
parseo y :func:`copy.deepcopy` para evitar mutaciones accidentales al
serializar.
"""

from __future__ import annotations

import copy
import csv
import json
import logging
from pathlib import Path
from typing import TYPE_CHECKING

from biblioteca.excepciones import (
    BibliotecaError,
    LibroNoEncontradoError,
    PersistenciaError,
)
from biblioteca.modelos.libro import Libro
from biblioteca.modelos.prestamo import Prestamo
from biblioteca.modelos.usuario import Usuario

if TYPE_CHECKING:  # solo para type hints, sin import circular en runtime
    from biblioteca.servicios.biblioteca import Biblioteca

logger = logging.getLogger("biblioteca")

#: Claves del diccionario de estado serializado.
CLAVE_LIBROS = "libros"
CLAVE_USUARIOS = "usuarios"
CLAVE_PRESTAMOS = "prestamos"


def guardar_estado(biblioteca: "Biblioteca", ruta: str | Path) -> Path:
    """Guarda el estado completo de la biblioteca en un archivo JSON.

    Args:
        biblioteca: instancia viva del sistema.
        ruta: archivo de destino (se crean los directorios padres si faltan).

    Returns:
        La ruta absoluta del archivo escrito.

    Raises:
        PersistenciaError: si el sistema de archivos o el JSON fallan.
    """
    destino = Path(ruta)
    try:
        destino.parent.mkdir(parents=True, exist_ok=True)
        # deepcopy: snapshot inmutable aunque la biblioteca siga mutando
        # mientras se serializa.
        estado = {
            "nombre": biblioteca.nombre,
            CLAVE_LIBROS: [copy.deepcopy(l).a_dict() for l in biblioteca._libros.values()],
            CLAVE_USUARIOS: [copy.deepcopy(u).a_dict() for u in biblioteca._usuarios.values()],
            # Desempaquetado avanzado: el historial completo se serializa tal cual.
            CLAVE_PRESTAMOS: [p.a_dict() for p in biblioteca.historial_prestamos()],
        }
        with destino.open("w", encoding="utf-8") as fh:
            json.dump(estado, fh, ensure_ascii=False, indent=2)
    except (OSError, TypeError) as err:
        raise PersistenciaError(f"No se pudo guardar el estado en {destino}") from err
    logger.info("Estado guardado en %s (%d libros, %d usuarios)", destino, len(estado[CLAVE_LIBROS]), len(estado[CLAVE_USUARIOS]))
    return destino


def cargar_estado(ruta: str | Path) -> "Biblioteca":
    """Reconstruye una :class:`Biblioteca` desde su archivo JSON.

    Args:
        ruta: archivo previamente escrito por :func:`guardar_estado`.

    Returns:
        La biblioteca con libros, usuarios e historial restaurados.

    Raises:
        PersistenciaError: si el archivo no existe, el JSON es inválido o
            falta una clave obligatoria (encadenado con ``raise from``).
    """
    origen = Path(ruta)
    try:
        contenido = origen.read_text(encoding="utf-8")
    except FileNotFoundError as err:
        raise PersistenciaError(f"El archivo {origen} no existe") from err
    except OSError as err:
        raise PersistenciaError(f"No se pudo leer {origen}") from err

    try:
        estado = json.loads(contenido)
    except json.JSONDecodeError as err:
        raise PersistenciaError(f"JSON inválido en {origen}: {err.msg} (línea {err.lineno})") from err

    from biblioteca.servicios.biblioteca import Biblioteca  # import diferido evita ciclo

    biblioteca = Biblioteca(nombre=str(estado.get("nombre", "Biblioteca")))
    try:
        for datos_libro in estado[CLAVE_LIBROS]:
            biblioteca.agregar_libro(Libro.desde_dict(datos_libro))
        for datos_usuario in estado[CLAVE_USUARIOS]:
            biblioteca.registrar_usuario(Usuario.desde_dict(datos_usuario))
        for datos_prestamo in estado[CLAVE_PRESTAMOS]:
            prestamo = Prestamo.desde_dict(datos_prestamo)
            biblioteca._prestamos.append(prestamo)
            if prestamo.esta_activo:
                biblioteca._activos[(prestamo.usuario_id, prestamo.libro_isbn)] = prestamo
                usuario = biblioteca._usuarios.get(prestamo.usuario_id)
                if usuario is not None and prestamo.libro_isbn not in usuario.libros_prestados:
                    usuario.libros_prestados.append(prestamo.libro_isbn)
    except KeyError as err:
        raise PersistenciaError(f"Falta la clave obligatoria {err} en {origen}") from err
    except BibliotecaError as err:
        raise PersistenciaError(f"Estado inconsistente en {origen}: {err}") from err

    logger.info("Estado cargado desde %s: %s", origen, biblioteca)
    return biblioteca


def exportar_reporte_csv(
    biblioteca: "Biblioteca",
    ruta: str | Path,
    *,
    incluir_prestamos: bool = True,
) -> Path:
    """Exporta un reporte del inventario (y préstamos) a CSV.

    Genera dos secciones o archivos según el modo: inventario con
    ``csv.DictWriter`` y, opcionalmente, el historial de préstamos.

    Args:
        biblioteca: instancia viva del sistema.
        ruta: archivo CSV de destino.
        incluir_prestamos: añade una segunda hoja ``<ruta>.prestamos.csv``.

    Returns:
        La ruta absoluta del CSV principal.

    Raises:
        PersistenciaError: si falla la escritura.
    """
    destino = Path(ruta)
    try:
        destino.parent.mkdir(parents=True, exist_ok=True)
        with destino.open("w", encoding="utf-8", newline="") as fh:
            campos = ["isbn", "titulo", "autor", "anio", "genero", "disponibles", "total"]
            writer = csv.DictWriter(fh, fieldnames=campos)
            writer.writeheader()
            for libro in biblioteca:
                writer.writerow(
                    {
                        "isbn": libro.isbn,
                        "titulo": libro.titulo,
                        "autor": libro.autor,
                        "anio": libro.anio,
                        "genero": libro.genero,
                        "disponibles": libro.cantidad_disponible,
                        "total": libro.cantidad_total,
                    }
                )

        if incluir_prestamos:
            ruta_prestamos = destino.with_suffix(".prestamos.csv")
            with ruta_prestamos.open("w", encoding="utf-8", newline="") as fh:
                campos = ["libro_isbn", "usuario_id", "prestamo", "esperada", "devolucion", "atraso_dias", "multa"]
                writer = csv.DictWriter(fh, fieldnames=campos)
                writer.writeheader()
                for prestamo in biblioteca.historial_prestamos():
                    try:
                        titulo = biblioteca.obtener_libro(prestamo.libro_isbn).titulo
                    except LibroNoEncontradoError:
                        titulo = prestamo.libro_isbn
                    writer.writerow(
                        {
                            "libro_isbn": titulo,
                            "usuario_id": prestamo.usuario_id,
                            "prestamo": prestamo.fecha_prestamo.date().isoformat(),
                            "esperada": prestamo.fecha_devolucion_esperada.date().isoformat(),
                            "devolucion": (
                                prestamo.fecha_devolucion_real.date().isoformat()
                                if prestamo.fecha_devolucion_real
                                else ""
                            ),
                            "atraso_dias": prestamo.dias_atraso,
                            "multa": f"{prestamo.multa:.2f}",
                        }
                    )
    except OSError as err:
        raise PersistenciaError(f"No se pudo exportar el CSV a {destino}") from err
    logger.info("Reporte CSV exportado a %s", destino)
    return destino
