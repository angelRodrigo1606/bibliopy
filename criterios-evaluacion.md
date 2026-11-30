# Criterios de evaluación 

| Criterio                                      | Descripción detallada                                                                 | Peso |
|-----------------------------------------------|---------------------------------------------------------------------------------------|------|
| **Diseño POO correcto**                       | Uso correcto de herencia, polimorfismo, encapsulamiento, composición, métodos especiales, `@property`, `@classmethod` y `@staticmethod`. Jerarquía de clases bien pensada. | 25%  |
| **Uso de excepciones personalizadas**         | Creación de excepciones propias, manejo adecuado de errores, uso de `raise from`, mensajes claros y manejo de casos límite. | 15%  |
| **Estructuras de datos + generadores**        | Uso correcto de `Counter`, `defaultdict`, `deque`, comprehensions, generadores con `yield`, evaluación perezosa y funciones como `enumerate`, `zip`, etc. | 15%  |
| **Decoradores + type hints**                  | Al menos un decorador propio funcional, uso correcto de type hints en la mayoría de métodos y funciones. | 10%  |
| **Organización en paquetes**                  | Estructura de carpetas clara, uso correcto de `__init__.py`, imports absolutos/relativos y separación de responsabilidades. | 10%  |
| **Persistencia (JSON/CSV)**                   | Guardado y carga completa del estado con JSON, exportación de reportes a CSV, uso de `pathlib` y manejo correcto de fechas. | 10%  |
| **Código limpio y legible**                   | Nombres descriptivos, funciones pequeñas, comentarios útiles (no excesivos), formato consistente y fácil de mantener. | 10%  |
| **Testing**                                   | Pruebas unitarias con `pytest`, uso de fixtures, parametrización y al menos algunos mocks. Cobertura razonable de los casos principales. | 5%   |

**Notas adicionales para la autoevaluación:**

- **Excelente (90-100%)**: Cumple casi todos los requisitos técnicos de forma correcta y limpia, con buena organización y manejo de errores robusto.
- **Bueno (75-89%)**: Cumple la mayoría de los requisitos, aunque puede faltar algún detalle (por ejemplo, pocos tests o algún generador incompleto).
- **Aceptable (60-74%)**: El sistema funciona, pero tiene problemas de diseño POO, poca separación de responsabilidades o manejo débil de excepciones.
- **Insuficiente (<60%)**: El código es difícil de seguir, no usa bien la POO o incumple varios requisitos técnicos importantes.