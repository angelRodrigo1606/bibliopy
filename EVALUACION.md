# Evaluación del proyecto Bibliopy

**Fecha:** 30 de noviembre de 2026
**Criterio de referencia:** [`criterios-evaluacion.md`](criterios-evaluacion.md)

---

## Veredicto: **91/100 — Excelente (banda baja)**

Verificado ejecutando `pytest`: **131 tests pasan** y `python -m biblioteca.main` corre completo sin errores.

---

## Puntuación por criterio

| Criterio | Peso | Nota | Comentario |
|---|---:|---:|---|
| Diseño POO | 25% | **23/25** | Jerarquía `Usuario` → `Estudiante`/`Profesor`/`Bibliotecario` con ABC y polimorfismo real. `@property`, `@classmethod`, `@staticmethod`, composición, `__slots__` y métodos especiales (`__eq__`, `__hash__`, `__lt__`, `__len__`, `__iter__`, `__contains__`, `__str__`, `__repr__`). |
| Excepciones personalizadas | 15% | **12.5/15** | 7 excepciones con base común, códigos y atributos (`LIB-001`, etc.). `raise from` en persistencia y búsquedas. Pero se usan `ValueError`/`PermissionError` nativos en varios puntos. |
| Estructuras + generadores | 15% | **14.5/15** | `Counter`, `defaultdict`, `deque`, comprehensions, `enumerate`, `zip`, `islice` y generadores lazy en búsquedas, historial, paginación y vencidos. |
| Decoradores + type hints | 10% | **9.5/10** | 3 decoradores propios (`log_operacion`, `validar_bibliotecario`, `medir_tiempo`) con `functools.wraps`; hints en casi todo el código. |
| Organización en paquetes | 10% | **9.5/10** | `modelos/`, `servicios/`, `utils/`, `excepciones.py`; `__init__.py` con `__all__`, imports absolutos y separación clara. |
| Persistencia JSON/CSV | 10% | **8.5/10** | Round-trip completo, `pathlib`, fechas ISO con zona horaria, CSV de inventario y préstamos. Hay un defecto real en el CSV (abajo). |
| Código limpio | 10% | **9/10** | Nombres descriptivos, docstrings útiles, funciones pequeñas y formato consistente. |
| Testing | 5% | **5/5** | 131 tests, fixtures, `parametrize`, `monkeypatch`, `tmp_path`; cubre modelos, servicio, persistencia y CLI. |

**Total: 91.5/100** (redondeo 91).

---

## Puntos fuertes

- La POO no es decorativa: el límite de préstamos es polimórfico y el factory `Usuario.desde_dict` reconstruye la subclase correcta.
- Los generadores son realmente lazy (hay tests que lo comprueban con `iter(gen) is gen` y `next()`).
- La caché por ISBN se invalida con una versión del catálogo, un detalle fino.
- El manejo de fechas y multas está bien resuelto, con `ahora()` inyectable para tests.
- La documentación y el README reflejan lo que el código hace.

---

## Defectos concretos encontrados

1. **Bug en el CSV de préstamos** — `biblioteca/utils/archivos.py:166-177`: la columna se llama `libro_isbn` pero se escribe el **título**, no el ISBN. El test `tests/test_persistencia.py:119` incluso valida el comportamiento erróneo (`activa["libro_isbn"] == "1984"`). Debería guardar el ISBN y, si se quiere, añadir una columna `titulo`.

2. **Permisos inconsistentes** — `biblioteca/servicios/biblioteca.py:200-214`: `eliminar_usuario` documenta “solo bibliotecarios”, recibe `solicitante` pero **no** lleva `@validar_bibliotecario`; el parámetro queda sin usar y cualquiera puede eliminar usuarios. Verificado: la operación se permite sin permisos.

3. **`agregar_libro` no valida rol** — `biblioteca/servicios/biblioteca.py:157-167`, aunque existe `puede_administrar_libros` (`modelos/usuario.py:113-116`) y el método `bibliotecarios()` (`biblioteca.py:386-388`), que prácticamente no se usan. La demo dice “Agregado por Elena”, pero no hay comprobación real.

4. **Excepción nativa para permisos** — `biblioteca/utils/decoradores.py:68-73` lanza `PermissionError` en vez de una excepción propia del dominio, lo que rompe la idea de capturar todo con `BibliotecaError`.

5. **`cargar_estado` frágil ante JSON malformado estructuralmente** — `biblioteca/utils/archivos.py:91-98`: si el JSON es una lista o un escalar, falla con `AttributeError` sin envolver en `PersistenciaError`. Igual ocurre si `Libro.desde_dict` lanza `ValueError` por datos corruptos: no se captura.

6. **Encapsulamiento filtrado** — `utils/archivos.py:57-60` y `100-111` acceden a `_libros`, `_usuarios`, `_activos` y `_prestamos`; `main.py:73-76` y `85-86` mutan `_cantidad_disponible` y `_activos` directamente. Funciona, pero debilita la separación de responsabilidades.

7. **Detalles menores**:
   - `devolver_libro(fecha: Any | None)` debería ser `datetime | None` (`biblioteca.py:253-256`).
   - El flag `--quiet` está invertido: `WARNING if quiet else ERROR` sube el nivel en vez de silenciarlo (`cli.py:138-140`).
   - `deque(maxlen=100)` en `libros_prestados` puede truncar silenciosamente si un bibliotecario supera 100 préstamos activos (`usuario.py:34`).
   - `medir_tiempo` y `ResumenLibro` están definidos pero no se usan.
   - `lru_cache` sobre un método de instancia retiene referencias a `self` y a los libros (`biblioteca.py:107-111`); funciona, pero conviene saberlo.

---

## Para subir a 95+

1. Corregir el CSV: `"libro_isbn": prestamo.libro_isbn` y añadir `"titulo"` como columna aparte; actualizar el test.
2. Añadir `@validar_bibliotecario` a `eliminar_usuario` y, si corresponde, a `agregar_libro`; o eliminar el parámetro `solicitante` si no se va a usar.
3. Crear `PermisoDenegadoError(BibliotecaError)` y usarla en el decorador.
4. Endurecer `cargar_estado`: validar que `estado` sea `dict` y envolver `ValueError`/`KeyError` en `PersistenciaError`.
5. Exponer una API pública mínima en `Biblioteca` para que persistencia y demo no toquen atributos privados.

Con esos ajustes, el proyecto quedaría claramente en **95-97**. Tal como está, es un trabajo **excelente**, con dos defectos funcionales localizados (CSV y permisos de `eliminar_usuario`) que impiden darle una nota más alta.
