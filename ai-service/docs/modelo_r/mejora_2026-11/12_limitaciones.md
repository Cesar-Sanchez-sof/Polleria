# 12. Limitaciones pendientes

## Del sistema

1. **Metas del benchmark no cumplidas**: EX 47,4 % (meta 60), VES 48,2 (meta 60), TS 32,0 % (meta 73).
   - La causa dominante es la proyección de columnas del SQL libre (117 de 184 fallos).
   - Ver `09_ex_ves_ts_350.md` y la propuesta de `08_reentrenamiento.md`.
2. **Catálogo de métricas acotado** a Estado de Resultados:
   - Ingresos operativos, costo de ventas, utilidades, márgenes, elemento o cuenta por prefijo y comparación de dos meses.
   - Las razones compuestas (por ejemplo, costo ÷ ingresos, ESP-037) y los indicadores de balance (liquidez, endeudamiento, rotación) se **rechazan con explicación**, no se calculan.
3. **Posibles falsos positivos de `UNAVAILABLE_RE`** con las siglas «roe» y «roa» dentro de otras palabras o nombres.
4. **«Proveedores» desvía a la ruta de saldo** de la cuenta 421, que pide período aunque la deuda vigente no lo requiere (ESP-060).
5. **`sin_datos` frente a 0**: cuando no hay movimientos, el sistema dice «sin datos» en lugar de «0». Es discutible (ESP-055, ESP-107).
6. **`dish_status` no es una lista cerrada** en el catálogo de módulos, así que no se detectan estados inventados (ESP-105).
7. **El RAG v2 solo se midió en local** y con etiquetas redactadas por el mismo equipo. Falta autorizar la colección experimental en Zilliz y medir su efecto en el prompt libre.
8. **El falso positivo de `JOIN_FANOUT`** se corrigió **después** de la corrida de 350. La cifra oficial incluye el defecto; la sensibilidad muestra que no cambia EX.
9. **Variabilidad:** el intérprete y XiYanSQL no son deterministas. Entre corridas sin cambios, EX varía unos ±3 pp. En el especializado, B, C y D difieren en ±2 o 3 casos.
10. **La bitácora `AI_TRACE_FILE` guarda la pregunta en texto**, con las sensibles enmascaradas. Es solo para entornos locales y de evaluación.

## Del ERP (se informan; no se cambiaron)

| Inconsistencia | Efecto | Recomendación |
|---|---|---|
| Costo de ventas = 40 % del subtotal de cada venta, no el costo real del kardex | La utilidad bruta y la neta son estimaciones | Registrar el costo real desde el kardex |
| Cuenta 709001 de prueba con tipo «Activo» dentro del elemento 7; 40111 con tipo «Ingreso» | Clasificar por tipo daría cifras incorrectas | Corregir el `type` en el plan de cuentas (el chatbot clasifica por prefijo, como el ERP) |
| Coexisten 70 y 701 | Riesgo de doble conteo si ambas tienen movimientos | Usar solo cuentas de detalle |
| Los sobrantes de caja se registran en 701 (ventas) | Inflan los ingresos operativos | Usar 759 u otra cuenta de otros ingresos |
| El Libro Mayor incluye asientos anulados; el Estado de Resultados no | Las dos vistas del ERP no cuadran | Unificar el filtro `status` |
| No existen cuentas 75, 77, 94 ni 95 | No hay otros ingresos, ingresos financieros ni gastos operativos separados | Completar el plan de cuentas si se requiere |
