# 📋 Planificación — Sistema de Gestión de Biblioteca (Bibliopy)

> Documento de planificación basado en `sistema-gestion-biblioteca.md`.
> Objetivo: construir un sistema de biblioteca digital en Python intermedio,
> con POO, estructuras de datos avanzadas, persistencia JSON/CSV y testing.

---

## 1. Visión general

Sistema de gestión de biblioteca que administra **libros**, **usuarios**
(estudiantes, profesores y bibliotecarios) y **préstamos**, con multas por
atraso, reportes y persistencia en JSON/CSV.

---

## 2. Estructura del proyecto

```
biblioteca/
├── __init__.py
├── modelos/
│   ├── __init__.py
│   ├── libro.py
│   ├── usuario.py
│   └── prestamo.py
├── excepciones.py
├── servicios/
│   ├── __init__.py
│   └── biblioteca.py
├── utils/
│   ├── __init__.py
│   ├── decoradores.py
│   └── archivos.py
└── main.py
tests/
├── test_libro.py
├── test_usuario.py
├── test_prestamo.py
├── test_biblioteca.py
└── test_persistencia.py
```

---

## 3. Fases y tareas puntuales

### 🏗️ Fase 0 — Preparación del entorno

- [ ] **T0.1** — Crear estructura de carpetas y archivos vacíos (paquete `biblioteca/`).
- [ ] **T0.2** — Crear entorno virtual (`python -m venv .venv`).
- [ ] **T0.3** — Crear `requirements.txt` con `pytest`.
- [ ] **T0.4** — Crear `README.md` con instrucciones de instalación y uso.
- [ ] **T0.5** — Configurar `pyproject.toml` (opcional, para type hints estrictos).

---

### 📦 Fase 1 — Excepciones personalizadas

**Archivo:** `biblioteca/excepciones.py`

- [ ] **T1.1** — Crear `BibliotecaError(Exception)` como excepción base.
- [ ] **T1.2** — Crear `LibroNoDisponibleError` (libro sin ejemplares disponibles).
- [ ] **T1.3** — Crear `LibroNoEncontradoError` (ISBN inexistente).
- [ ] **T1.4** — Crear `UsuarioNoEncontradoError` (ID inexistente).
- [ ] **T1.5** — Crear `LimitePrestamosError` (excede máximo por tipo de usuario).
- [ ] **T1.6** — Crear `PrestamoNoEncontradoError` (devolución sin préstamo activo).
- [ ] **T1.7** — Crear `OperacionInvalidaError` (ej.: eliminar libro con préstamos activos).

---

### 📚 Fase 2 — Modelo `Libro`

**Archivo:** `biblioteca/modelos/libro.py`

- [ ] **T2.1** — Crear dataclass/clase `Libro` con: `isbn`, `titulo`, `autor`, `anio`, `genero`, `cantidad_total`, `cantidad_disponible`.
- [ ] **T2.2** — Implementar `@property` + `@property.setter` para `cantidad_disponible` (encapsulamiento, validación de rangos).
- [ ] **T2.3** — Implementar `@property esta_disponible` → `cantidad_disponible > 0`.
- [ ] **T2.4** — Implementar métodos `prestar_ejemplar()` y `devolver_ejemplar()`.
- [ ] **T2.5** — Métodos especiales: `__str__`, `__repr__`, `__eq__` (por ISBN), `__lt__` (por título), `__hash__`.
- [ ] **T2.6** — `@classmethod desde_dict()` y método `a_dict()` (para serialización JSON).
- [ ] **T2.7** — Type hints en todos los métodos.

---

### 👥 Fase 3 — Modelo `Usuario` (herencia + polimorfismo)

**Archivo:** `biblioteca/modelos/usuario.py`

- [ ] **T3.1** — Crear clase abstracta `Usuario(ABC)` con: `id`, `nombre`, `email`, `libros_prestados` (lista).
- [ ] **T3.2** — Encapsulamiento: `id` y `email` como `@property` con validación.
- [ ] **T3.3** — Atributo abstracto/método polimórfico `limite_prestamos`:
  - `Estudiante` → 3
  - `Profesor` → 5
  - `Bibliotecario` → sin límite (`math.inf` o `None`).
- [ ] **T3.4** — `Bibliotecario` con método extra: `puede_administrar_libros = True`.
- [ ] **T3.5** — Método polimórfico `puede_prestar(cantidad)` que use `limite_prestamos`.
- [ ] **T3.6** — Métodos especiales: `__str__`, `__repr__`, `__eq__` (por ID).
- [ ] **T3.7** — `@staticmethod validar_email(email)` (regex básica).
- [ ] **T3.8** — `@classmethod desde_dict()` polimórfico (reconstruye subclase según campo `tipo`).
- [ ] **T3.9** — `libros_prestados` como `collections.deque` (historial ordenado).

---

### 🔄 Fase 4 — Modelo `Prestamo`

**Archivo:** `biblioteca/modelos/prestamo.py`

- [ ] **T4.1** — Crear clase `Prestamo` con: `libro_isbn`, `usuario_id`, `fecha_prestamo`, `fecha_devolucion_esperada`, `fecha_devolucion_real` (opcional).
- [ ] **T4.2** — Usar `datetime` (con `timezone` local) al registrar fechas.
- [ ] **T4.3** — `@property dias_atraso` → días excedidos desde la fecha esperada (0 si no hay atraso).
- [ ] **T4.4** — `@property esta_atrasado` → bool.
- [ ] **T4.5** — `@property multa` → `dias_atraso * 0.50` (constante `MULTA_POR_DIA = 0.50`).
- [ ] **T4.6** — `@property esta_activo` → aún no devuelto.
- [ ] **T4.7** — Métodos especiales: `__str__`, `__repr__`, `__eq__`.
- [ ] **T4.8** — `a_dict()` / `@classmethod desde_dict()`.

---

### 🏛️ Fase 5 — Servicio `Biblioteca` (núcleo del sistema)

**Archivo:** `biblioteca/servicios/biblioteca.py`

- [ ] **T5.1** — Crear clase `Biblioteca` con composición: `libros` (dict ISBN → Libro), `usuarios` (dict ID → Usuario), `prestamos` (list/deque de Prestamo), `historial` (deque maxlen).
- [ ] **T5.2** — Usar `collections.Counter` para contar préstamos por libro (reporte de más prestados).
- [ ] **T5.3** — Usar `collections.defaultdict` para agrupar préstamos por usuario o género.
- [ ] **T5.4** — `agregar_libro(libro)` — valida duplicado por ISBN.
- [ ] **T5.5** — `eliminar_libro(isbn)` — solo si no hay ejemplares prestados; los bibliotecarios pueden.
- [ ] **T5.6** — `registrar_usuario(usuario)` — valida duplicado por ID.
- [ ] **T5.7** — `buscar_libros(...)` — búsqueda flexible por título, autor, género o ISBN (argumentos opcionales).
- [ ] **T5.8** — `buscar_libros(...)` con **generador** (`yield`) y `functools.lru_cache` para búsquedas frecuentes.
- [ ] **T5.9** — `prestar_libro(isbn, usuario_id)`:
  - Verifica que existan libro y usuario (excepciones personalizadas).
  - Verifica disponibilidad (`LibroNoDisponibleError`).
  - Verifica límite por tipo de usuario (`LimitePrestamosError`).
  - Actualiza `cantidad_disponible`, `libros_prestados` del usuario, crea `Prestamo`.
  - Decorado con `@log_operacion`.
- [ ] **T5.10** — `devolver_libro(isbn, usuario_id)`:
  - Busca préstamo activo (`PrestamoNoEncontradoError`).
  - Actualiza `fecha_devolucion_real`, restaura `cantidad_disponible`.
  - Calcula multa si hay atraso.
- [ ] **T5.11** — Generador `historial_prestamos()` (lazy) que recorra todo el historial con `yield`.
- [ ] **T5.12** — `reporte_libros_mas_prestados(n)` — usa `Counter.most_common(n)`.
- [ ] **T5.13** — `usuarios_con_deuda()` — list/dict comprehension sobre préstamos atrasados.
- [ ] **T5.14** — Reportes extra: libros por género (`defaultdict`), préstamos activos por usuario.
- [ ] **T5.15** — Comprehensions obligatorias: al menos 2 list, 1 dict y 1 set comprehension.
- [ ] **T5.16** — Usar `enumerate` y `zip` en al menos un reporte (ej. ranking con posición).

---

### 🧰 Fase 6 — Utils: decoradores

**Archivo:** `biblioteca/utils/decoradores.py`

- [ ] **T6.1** — Crear decorador `@log_operacion(func)` que registre nombre de operación, argumentos y timestamp (a consola o `logging`).
- [ ] **T6.2** — Crear decorador `@validar_usuario(tipo_requerido)` que verifique el tipo de usuario antes de ejecutar (ej. solo bibliotecarios pueden eliminar libros).
- [ ] **T6.3** — Decorador con `functools.wraps` para preservar metadatos.
- [ ] **T6.4** — Opcional: decorador `@medir_tiempo` para performance.

---

### 💾 Fase 7 — Persistencia

**Archivo:** `biblioteca/utils/archivos.py`

- [ ] **T7.1** — `guardar_estado(biblioteca, ruta)` — serializa libros, usuarios y préstamos a JSON usando `pathlib.Path`.
- [ ] **T7.2** — `cargar_estado(ruta) -> Biblioteca` — reconstruye el objeto completo (usa `raise from` si falla el parseo).
- [ ] **T7.3** — `exportar_reporte_csv(biblioteca, ruta)` — exporta reporte a CSV con `csv.DictWriter`.
- [ ] **T7.4** — Usar `pathlib.Path` en todas las rutas (crear directorios con `mkdir(parents=True, exist_ok=True)`).
- [ ] **T7.5** — Manejo de `FileNotFoundError` y `json.JSONDecodeError` con `raise from`.
- [ ] **T7.6** — `copy.deepcopy` donde sea necesario (evitar mutaciones accidentales al serializar).

---

### 🚀 Fase 8 — `main.py` (casos de uso)

**Archivo:** `biblioteca/main.py`

- [ ] **T8.1** — Demostrar flujo completo: crear biblioteca → agregar libros y usuarios → prestar → devolver → reportes → guardar/cargar.
- [ ] **T8.2** — Bloque `if __name__ == "__main__":` con datos de ejemplo.
- [ ] **T8.3** — Demostrar manejo de excepciones (`try/except` en operaciones esperadas a fallar).
- [ ] **T8.4** — Mostrar salida de reportes por consola.

---

### 🧪 Fase 9 — Testing

**Carpeta:** `tests/`

- [ ] **T9.1** — `test_libro.py` — prestamo/devolución de ejemplares, propiedades.
- [ ] **T9.2** — `test_usuario.py` — límites de préstamo por tipo (con `@pytest.mark.parametrize`).
- [ ] **T9.3** — `test_prestamo.py` — cálculo de atraso y multa (con fechas fijas o `freezegun`).
- [ ] **T9.4** — `test_biblioteca.py` — préstamo exitoso, libro inexistente, límite excedido, disponibilidad agotada.
- [ ] **T9.5** — `test_persistencia.py` — guardar/cargar round-trip, con `tmp_path` fixture.
- [ ] **T9.6** — Usar fixtures (biblioteca con datos de ejemplo) y al menos un mock (`monkeypatch` o `unittest.mock`).
- [ ] **T9.7** — Verificar `pytest` pasa: `pytest -v` sin errores.

---

### ✨ Fase 10 — Extras (nivel intermedio alto)

- [ ] **T10.1** — Generador lazy para historial grande (paginado con `islice`).
- [ ] **T10.2** — `functools.lru_cache` en búsqueda por ISBN.
- [ ] **T10.3** — Desempaquetado avanzado (`*args`, `**kwargs`, `first, *rest`) en reportes.
- [ ] **T10.4** — CLI simple con `argparse` (opcional).
- [ ] **T10.5** — README final con capturas de salida de ejemplo.

---

## 4. Mapa Mermaid — Diagrama de clases

```mermaid
classDiagram
    direction TB

    class BibliotecaError {
        <<exception>>
    }
    class LibroNoDisponibleError
    class LibroNoEncontradoError
    class UsuarioNoEncontradoError
    class LimitePrestamosError
    class PrestamoNoEncontradoError
    class OperacionInvalidaError

    BibliotecaError <|-- LibroNoDisponibleError
    BibliotecaError <|-- LibroNoEncontradoError
    BibliotecaError <|-- UsuarioNoEncontradoError
    BibliotecaError <|-- LimitePrestamosError
    BibliotecaError <|-- PrestamoNoEncontradoError
    BibliotecaError <|-- OperacionInvalidaError

    class Usuario {
        <<abstract>>
        +id : str
        +nombre : str
        +email : str
        +libros_prestados : deque
        +limite_prestamos* : int|inf
        +puede_prestar() bool
        +__eq__ , __str__ , __repr__
    }
    class Estudiante {
        +limite_prestamos = 3
    }
    class Profesor {
        +limite_prestamos = 5
    }
    class Bibliotecario {
        +limite_prestamos = inf
        +puede_administrar_libros = True
    }

    Usuario <|-- Estudiante
    Usuario <|-- Profesor
    Usuario <|-- Bibliotecario

    class Libro {
        +isbn : str
        +titulo : str
        +autor : str
        +anio : int
        +genero : str
        +cantidad_total : int
        -_cantidad_disponible : int
        +esta_disponible : bool
        +prestar_ejemplar()
        +devolver_ejemplar()
        +desde_dict()$ a_dict()
    }

    class Prestamo {
        +libro_isbn : str
        +usuario_id : str
        +fecha_prestamo : datetime
        +fecha_devolucion_esperada : datetime
        +fecha_devolucion_real : datetime?
        +dias_atraso : int
        +esta_atrasado : bool
        +multa : float
    }

    class Biblioteca {
        -libros : dict~str, Libro~
        -usuarios : dict~str, Usuario~
        -prestamos : deque~Prestamo~
        +agregar_libro(libro)
        +eliminar_libro(isbn)
        +registrar_usuario(usuario)
        +buscar_libros()*
        +prestar_libro(isbn, usuario_id)
        +devolver_libro(isbn, usuario_id)
        +historial_prestamos()*
        +reporte_libros_mas_prestados(n)
        +usuarios_con_deuda()
        +guardar_estado(ruta)
        +cargar_estado(ruta)$
    }

    class log_operacion {
        <<decorator>>
    }

    Biblioteca "1" *-- "many" Libro : composición
    Biblioteca "1" *-- "many" Usuario : composición
    Biblioteca "1" *-- "many" Prestamo : composición
    Prestamo "many" --> "1" Libro : isbn
    Prestamo "many" --> "1" Usuario : usuario_id
    Biblioteca ..> log_operacion : decorado con
    Biblioteca ..> BibliotecaError : lanza
    Prestamo ..> Libro : referencia por ISBN
```

---

## 5. Mapa Mermaid — Flujo de un préstamo

```mermaid
flowchart TD
    A[prestar_libro isbn, usuario_id] --> B{¿Existe el libro?}
    B -- No --> E1[raise LibroNoEncontradoError]
    B -- Sí --> C{¿Existe el usuario?}
    C -- No --> E2[raise UsuarioNoEncontradoError]
    C -- Sí --> D{¿Libro disponible?}
    D -- No --> E3[raise LibroNoDisponibleError]
    D -- Sí --> F{¿Bajo su límite de préstamos?}
    F -- No --> E4[raise LimitePrestamosError]
    F -- Sí --> G[Crear Prestamo con fechas]
    G --> H[Actualizar cantidad_disponible]
    H --> I[Agregar a libros_prestados del usuario]
    I --> J[Registrar en historial + log_operacion]
    J --> K[✅ Préstamo exitoso]
```

---

## 6. Mapa Mermaid — Cronograma (Gantt)

```mermaid
gantt
    title Cronograma de implementación de Bibliopy
    dateFormat  YYYY-MM-DD
    axisFormat  %d %b

    section Fase 0-1
    Preparación del entorno        :f0, 2026-12-01, 1d
    Excepciones personalizadas     :f1, after f0, 1d

    section Fase 2-4
    Modelo Libro                   :f2, after f1, 1d
    Modelo Usuario (herencia)      :f3, after f2, 1d
    Modelo Prestamo                :f4, after f3, 1d

    section Fase 5-6
    Servicio Biblioteca (núcleo)   :f5, after f4, 2d
    Decoradores utils              :f6, after f5, 1d

    section Fase 7-8
    Persistencia JSON/CSV          :f7, after f6, 1d
    main.py casos de uso           :f8, after f7, 1d

    section Fase 9-10
    Testing con pytest             :f9, after f8, 2d
    Extras (lazy, lru_cache)       :f10, after f9, 1d
    Refinamiento y README          :f11, after f10, 1d
```

---

## 7. Checklist de requisitos técnicos

| Tema | Dónde se aplica | Estado |
|------|-----------------|--------|
| Clases abstractas / herencia | `Usuario(ABC)` → Estudiante, Profesor, Bibliotecario | ✅ |
| Polimorfismo | `limite_prestamos` abstracto, implementado por rol | ✅ |
| Encapsulamiento + `@property` | `Libro.cantidad_disponible`, `Prestamo.multa`, `Usuario.email` | ✅ |
| Métodos de clase / estáticos | `Libro.desde_dict()`, `Usuario.validar_email()` | ✅ |
| Métodos especiales | `__str__`, `__repr__`, `__eq__`, `__lt__`, `__hash__`, `__len__`, `__iter__`, `__contains__` | ✅ |
| Composición | `Biblioteca` tiene libros, usuarios y préstamos | ✅ |
| `Counter`, `defaultdict`, `deque` | Reportes (más prestados), deudas, historial | ✅ |
| Comprehensions (list/dict/set) | `libros_disponibles()`, `usuarios_con_deuda()`, `generos()` | ✅ |
| Generadores (`yield`) | `buscar_libros()`, `historial_prestamos()`, `paginar_historial()` | ✅ |
| `enumerate`, `zip`, desempaquetado | `resumen_inventario()`, paginación (`*args`, sentinel) | ✅ |
| Decorador propio | `@log_operacion`, `@validar_bibliotecario`, `@medir_tiempo` | ✅ |
| Type hints | En toda la base de código | ✅ |
| Excepciones personalizadas | `biblioteca/excepciones.py` (7 errores jerárquicos) | ✅ |
| `raise from` | Persistencia (FileNotFoundError, JSONDecodeError, KeyError) | ✅ |
| `pathlib` + `datetime` | Persistencia y modelo Prestamo (con zona horaria) | ✅ |
| `functools.lru_cache` | `Biblioteca.obtener_libro()` con invalidación por versión | ✅ |
| `copy.deepcopy` | `guardar_estado()` (snapshot inmutable) | ✅ |
| pytest (fixtures, parametrize, mocks) | 131 tests: fixtures, parametrize, monkeypatch, tmp_path | ✅ |
| CLI con `argparse` | `biblioteca/cli.py` con 6 subcomandos | ✅ |

---

## 8. Orden de ejecución recomendado

```
Fase 0 → Fase 1 → Fase 2 → Fase 3 → Fase 4 → Fase 5 → Fase 6 → Fase 7 → Fase 8 → Fase 9 → Fase 10
```

> 💡 **Consejo:** completar las fases 1-4 (modelos) antes de tocar el núcleo
> (fase 5), y escribir los tests justo después de cada modelo para detectar
> errores temprano (opcionalmente en paralelo con TDD).
