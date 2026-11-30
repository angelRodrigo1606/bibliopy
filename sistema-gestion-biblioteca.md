## Sistema de Gestión de Biblioteca (Biblioteca Digital)

### Descripción del problema

Debes crear un sistema de biblioteca que permita gestionar libros, usuarios y préstamos. El sistema debe ser robusto, bien organizado y usar buenas prácticas de Python intermedio.

### Requisitos funcionales

1. **Libros**
   - Cada libro tiene: ISBN, título, autor, año, género, cantidad total de ejemplares y cantidad disponible.
   - Debe poder prestarse y devolverse.
   - Debe saber si está disponible.

2. **Usuarios**
   - Tipos de usuarios: `Estudiante`, `Profesor` y `Bibliotecario`.
   - Todos tienen: ID, nombre, email y lista de libros prestados.
   - Los estudiantes pueden tener máximo 3 libros prestados.
   - Los profesores pueden tener máximo 5 libros prestados.
   - Los bibliotecarios no tienen límite y además pueden agregar/eliminar libros.

3. **Préstamos**
   - Registrar fecha de préstamo y fecha de devolución esperada.
   - Calcular si un libro está atrasado.
   - Generar multas por atraso (por ejemplo $0.50 por día).

4. **Biblioteca**
   - Debe poder:
     - Agregar y eliminar libros
     - Buscar libros por título, autor, género o ISBN
     - Registrar préstamos y devoluciones
     - Mostrar reportes (libros más prestados, usuarios con deudas, etc.)
     - Guardar y cargar el estado completo del sistema en archivos JSON y CSV

### Requisitos técnicos (usa estos temas)

Debes aplicar **obligatoriamente** la mayoría de estos conceptos:

**POO**
- Clases abstractas / herencia
- Polimorfismo (métodos que se comportan diferente según el tipo de usuario)
- Encapsulamiento + `@property`
- Métodos de clase y estáticos
- Métodos especiales (`__str__`, `__repr__`, `__eq__`, `__lt__`, etc.)
- Composición (la Biblioteca **tiene** libros y usuarios)

**Estructuras de datos y generadores**
- Usar `collections.Counter`, `defaultdict` y `deque`
- List / dict / set comprehensions
- Generadores (`yield`) para recorrer grandes listas de libros o historial
- `enumerate`, `zip`, desempaquetado avanzado

**Decoradores y funciones avanzadas**
- Al menos un decorador propio (ejemplo: `@log_operacion` o `@validar_usuario`)
- Uso de `@property`, `@classmethod` y `@staticmethod`
- Type hints en la mayoría de las funciones

**Excepciones**
- Crear excepciones personalizadas (`LibroNoDisponibleError`, `LimitePrestamosError`, `UsuarioNoEncontradoError`, etc.)
- Usar `raise from` cuando corresponda

**Módulos y paquetes**
- Organiza el código en un paquete con al menos esta estructura:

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
```

**Persistencia**
- Guardar y cargar el estado con JSON
- Exportar reportes a CSV
- Usar `pathlib` y `datetime` (con zonas horarias si quieres)

**Testing (opcional pero muy recomendado)**
- Escribe al menos 5-8 tests con `pytest` (fixtures, parametrize, mocks)

**Extra (nivel intermedio alto)**
- Implementar un generador que produzca el historial de préstamos de forma lazy
- Usar `functools.lru_cache` en alguna búsqueda frecuente
- Controlar copias profundas cuando sea necesario

---

### Casos de uso que debe soportar el `main.py`

```python
# Ejemplo de flujo mínimo esperado:

biblioteca = Biblioteca()

# Agregar libros y usuarios
biblioteca.agregar_libro(...)
biblioteca.registrar_usuario(Estudiante(...))
biblioteca.registrar_usuario(Profesor(...))

# Prestar y devolver
biblioteca.prestar_libro(isbn, usuario_id)
biblioteca.devolver_libro(isbn, usuario_id)

# Búsquedas y reportes
biblioteca.buscar_libros(autor="García Márquez")
biblioteca.reporte_libros_mas_prestados()
biblioteca.usuarios_con_deuda()

# Persistencia
biblioteca.guardar_estado("estado_biblioteca.json")
biblioteca.cargar_estado("estado_biblioteca.json")
```


