"""Consultas compuestas (``AI_COMPOSITE``): planificación tipada, ejecución por pasos y cálculo verificable.

- ``plan``: plan tipado (pasos + operaciones de una lista cerrada) y su validación como grafo acíclico.
- ``periods``: períodos de una comparación (meses, años, semanas, rangos, actual frente al anterior).
- ``rewrite``: el SQL ya validado de un paso con las fechas de otro período (mismos filtros y definiciones).
- ``compute``: operaciones con ``Decimal`` (unidades, división por cero, NULL).

El intérprete nunca ejecuta nada: describe pasos y operaciones; el backend valida, ejecuta y calcula.
"""
