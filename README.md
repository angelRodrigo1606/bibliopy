# 📚 Bibliopy — Sistema de Gestión de Biblioteca

Sistema de biblioteca digital en Python que gestiona **libros**, **usuarios**
(estudiantes, profesores y bibliotecarios) y **préstamos**, con multas por
atraso, reportes y persistencia en JSON/CSV.

## Características

- 📖 **Libros**: ISBN, título, autor, año, género y control de ejemplares disponibles.
- 👥 **Usuarios** con herencia y polimorfismo: `Estudiante` (máx. 3 libros), `Profesor` (máx. 5), `Bibliotecario` (sin límite, administra el catálogo).
- 🔄 **Préstamos** con fechas, detección de atrasos y multas ($0.50/día).
- 🏛️ **Biblioteca**: búsquedas flexibles (título, autor, género, ISBN), reportes (más prestados, usuarios con deuda) y estadísticas.
- 💾 **Persistencia**: guardar/cargar estado completo en JSON y exportar reportes a CSV.
- 🧪 **Testing**: suite completa con `pytest` (fixtures, parametrize, mocks).

## Instalación

```bash
# Crear entorno virtual
python3 -m venv .venv
source .venv/bin/activate   # Linux / macOS
# .venv\Scripts\activate    # Windows

# Instalar dependencias
pip install -r requirements.txt
```

## Uso

```bash
# Ejecutar la demo completa
python -m biblioteca.main

# Ejecutar los tests
pytest
```

## Ejemplo de flujo

```python
from biblioteca.servicios.biblioteca import Biblioteca
from biblioteca.modelos.libro import Libro
from biblioteca.modelos.usuario import Estudiante, Profesor

biblioteca = Biblioteca()

biblioteca.agregar_libro(Libro("978-0307474728", "Cien años de soledad", "Gabriel García Márquez", 1967, "Novela", 3))
biblioteca.registrar_usuario(Estudiante("E-001", "Ana Torres", "ana@escuela.edu"))

biblioteca.prestar_libro("978-0307474728", "E-001")
biblioteca.devolver_libro("978-0307474728", "E-001")

biblioteca.buscar_libros(autor="García Márquez")
biblioteca.reporte_libros_mas_prestados()
biblioteca.usuarios_con_deuda()

biblioteca.guardar_estado("estado_biblioteca.json")
biblioteca.cargar_estado("estado_biblioteca.json")
```

## Estructura del proyecto

```
biblioteca/
├── __init__.py
├── modelos/        # Libro, Usuario (abstracta + 3 subclases), Prestamo
├── excepciones.py  # Excepciones personalizadas del dominio
├── servicios/      # Biblioteca (núcleo del sistema)
├── utils/          # Decoradores y persistencia (JSON/CSV)
└── main.py         # Demo con los casos de uso
tests/              # Suite de tests con pytest
```

La planificación completa con tareas por fase está en [`PLANIFICACION.md`](PLANIFICACION.md).
