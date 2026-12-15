# Reporte de evaluación Text-to-SQL — 2

| Agente | Casos | EX | VES | Correctas | Incorrectas | Errores | Ejecutadas |
|---|---:|---:|---:|---:|---:|---:|---:|
| chatgpt oss 120 b | 350 | 91.14% | 0.89 | 319 | 22 | 9 | 341 |

**chatgpt oss 120 b**:
- **EX (Execution Accuracy)**: compara el resultado devuelto en base de datos ignorando el orden de filas y los alias de columnas. Fórmula: `Correctas / Casos = 319 / 350 = 91.14%`.
- **Desglose de ejecución**:
  - **Correctas (EX OK)**: 319 (91.14%) — consultas ejecutadas cuyos datos coincidieron exactamente con el SQL gold.
  - **Incorrectas**: 22 (6.29%) — consultas que se ejecutaron en PostgreSQL sin error pero cuyos datos devueltos difieren del gold.
  - **Errores**: 9 (2.57%) — consultas con error de ejecución en base de datos (sintaxis, timeout o permisos).
  - **Ejecutadas en total**: 341 (97.43%) — total de consultas que completaron su ejecución en PostgreSQL (Correctas + Incorrectas).
- **VES (Valid Efficiency Score)**: media de `sqrt(tiempo_gold / tiempo_generado)`, limitada a 1; las respuestas incorrectas o con error valen 0.

<details><summary>TEST-001 — EX=True, VES=0.92</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=0.92045200000000005 -->

**Pregunta**

¿Cuál fue el importe total de los comprobantes emitidos en enero de 2026?

**SQL gold**

```sql
SELECT COALESCE(SUM(si.total_amount), 0) AS total FROM sales_invoice si WHERE si.status = 'Issued' AND si.issued_at >= DATE '2026-01-01' AND si.issued_at < DATE '2026-02-01' LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "total": "165.00"
  }
]
```

**SQL generada**

```sql
SELECT COALESCE(SUM(si.total_amount), 0) AS total_importe FROM public.sales_invoice AS si WHERE si.issued_at >= CAST('2026-01-01' AS DATE) AND si.issued_at < CAST('2026-02-01' AS DATE) LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "total_importe": "165.00"
  }
]
```

</details>

<details><summary>TEST-002 — EX=True, VES=1.00</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=1 -->

**Pregunta**

¿Cuánto se facturó por cada tipo de comprobante en enero de 2026?

**SQL gold**

```sql
SELECT si.voucher_type, SUM(si.total_amount) AS total FROM sales_invoice si WHERE si.status = 'Issued' AND si.issued_at >= DATE '2026-01-01' AND si.issued_at < DATE '2026-02-01' GROUP BY si.voucher_type ORDER BY total DESC LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "voucher_type": "Boleta",
    "total": "110.00"
  },
  {
    "voucher_type": "Factura",
    "total": "55.00"
  }
]
```

**SQL generada**

```sql
SELECT si.voucher_type AS voucher_type, COALESCE(SUM(si.total_amount), 0) AS total_facturado FROM public.sales_invoice AS si WHERE si.issued_at >= CAST('2026-01-01' AS DATE) AND si.issued_at < CAST('2026-02-01' AS DATE) GROUP BY si.voucher_type LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "voucher_type": "Boleta",
    "total_facturado": "110.00"
  },
  {
    "voucher_type": "Factura",
    "total_facturado": "55.00"
  }
]
```

</details>

<details><summary>TEST-003 — EX=True, VES=0.97</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=0.969723 -->

**Pregunta**

¿Cuánto se cobró por cada medio de pago en enero de 2026?

**SQL gold**

```sql
SELECT pt.name AS medio, SUM(sp.amount) AS total FROM sales_payment sp JOIN payment_type pt ON pt.id = sp.payment_type_id WHERE sp.paid_at >= DATE '2026-01-01' AND sp.paid_at < DATE '2026-02-01' GROUP BY pt.id, pt.name ORDER BY total DESC LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "medio": "Tarjeta",
    "total": "95.00"
  },
  {
    "medio": "Efectivo",
    "total": "70.00"
  }
]
```

**SQL generada**

```sql
SELECT pt.name AS medio_pago, COALESCE(SUM(sp.amount), 0) AS total_cobrado FROM public.sales_payment AS sp JOIN public.payment_type AS pt ON sp.payment_type_id = pt.id WHERE sp.paid_at >= CAST('2026-01-01' AS DATE) AND sp.paid_at < CAST('2026-02-01' AS DATE) GROUP BY pt.name ORDER BY total_cobrado DESC LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "medio_pago": "Tarjeta",
    "total_cobrado": "95.00"
  },
  {
    "medio_pago": "Efectivo",
    "total_cobrado": "70.00"
  }
]
```

</details>

<details><summary>TEST-004 — EX=True, VES=0.97</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=0.97059399999999996 -->

**Pregunta**

¿Cuántos pedidos cerrados para llevar hubo en enero de 2026?

**SQL gold**

```sql
SELECT COUNT(*) AS total FROM sales_order so WHERE so.order_type = 'Llevar' AND so.status = 'Closed' AND so.ordered_at >= DATE '2026-01-01' AND so.ordered_at < DATE '2026-02-01' LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "total": 1
  }
]
```

**SQL generada**

```sql
SELECT COUNT(*) AS total_pedidos FROM public.sales_order AS so WHERE so.order_type = 'Llevar' AND so.status = 'Closed' AND so.ordered_at >= CAST('2026-01-01' AS DATE) AND so.ordered_at < CAST('2026-02-01' AS DATE) LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "total_pedidos": "1"
  }
]
```

</details>

<details><summary>TEST-005 — EX=True, VES=0.99</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=0.98702699999999999 -->

**Pregunta**

¿Qué productos vendieron más unidades en pedidos cerrados durante enero de 2026?

**SQL gold**

```sql
SELECT p.name, SUM(oi.quantity) AS unidades FROM sales_order so JOIN order_item oi ON oi.order_id = so.id JOIN product p ON p.id = oi.product_id WHERE so.status = 'Closed' AND p.sellable = TRUE AND so.ordered_at >= DATE '2026-01-01' AND so.ordered_at < DATE '2026-02-01' GROUP BY p.id, p.name ORDER BY unidades DESC LIMIT 5
```

**Respuesta SQL gold**

```json
[
  {
    "name": "Pollo a la brasa de prueba",
    "unidades": 3
  }
]
```

**SQL generada**

```sql
SELECT p.name AS name, SUM(oi.quantity) AS total_units FROM public.sales_order AS so JOIN public.order_item AS oi ON oi.order_id = so.id JOIN public.product AS p ON p.id = oi.product_id WHERE so.status = 'Closed' AND so.ordered_at >= CAST('2026-01-01' AS DATE) AND so.ordered_at < CAST('2026-02-01' AS DATE) GROUP BY p.name ORDER BY total_units DESC LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "name": "Pollo a la brasa de prueba",
    "total_units": "3"
  }
]
```

</details>

<details><summary>TEST-006 — EX=True, VES=1.00</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=1 -->

**Pregunta**

¿Cuál fue el total vendido por canal de pedido en enero de 2026?

**SQL gold**

```sql
SELECT so.order_type, SUM(oi.subtotal) AS total FROM sales_order so JOIN order_item oi ON oi.order_id = so.id WHERE so.status = 'Closed' AND so.ordered_at >= DATE '2026-01-01' AND so.ordered_at < DATE '2026-02-01' GROUP BY so.order_type ORDER BY total DESC LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "order_type": "Mesa",
    "total": "110.00"
  },
  {
    "order_type": "Llevar",
    "total": "55.00"
  }
]
```

**SQL generada**

```sql
SELECT so.order_type AS canal, COALESCE(SUM(si.total_amount), 0) AS total_vendido FROM public.sales_invoice AS si JOIN public.sales_order AS so ON si.order_id = so.id WHERE si.issued_at >= CAST('2026-01-01' AS DATE) AND si.issued_at < CAST('2026-02-01' AS DATE) GROUP BY so.order_type LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "canal": "Llevar",
    "total_vendido": "55.00"
  },
  {
    "canal": "Mesa",
    "total_vendido": "110.00"
  }
]
```

</details>

<details><summary>TEST-007 — EX=True, VES=1.00</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=1 -->

**Pregunta**

¿Cuántos pedidos cerrados se atendieron en cada mesa durante enero de 2026?

**SQL gold**

```sql
SELECT dt.number AS mesa, COUNT(DISTINCT so.id) AS pedidos FROM sales_order so JOIN order_table ot ON ot.order_id = so.id JOIN dining_table dt ON dt.id = ot.table_id WHERE so.status = 'Closed' AND so.order_type = 'Mesa' AND so.ordered_at >= DATE '2026-01-01' AND so.ordered_at < DATE '2026-02-01' GROUP BY dt.id, dt.number ORDER BY dt.number LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "mesa": 99,
    "pedidos": 1
  }
]
```

**SQL generada**

```sql
SELECT dt.number AS mesa, COUNT(*) AS pedidos_cerrados FROM public.sales_order AS so JOIN public.order_table AS ot ON ot.order_id = so.id JOIN public.dining_table AS dt ON dt.id = ot.table_id WHERE so.status = 'Closed' AND so.ordered_at >= CAST('2026-01-01' AS DATE) AND so.ordered_at < CAST('2026-02-01' AS DATE) GROUP BY dt.number ORDER BY mesa LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "mesa": "99",
    "pedidos_cerrados": "1"
  }
]
```

</details>

<details><summary>TEST-008 — EX=False, VES=0.00</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=false ves=0 -->

**Pregunta**

¿Cuál fue el total de facturas de compra activas en enero de 2026?

**SQL gold**

```sql
SELECT COALESCE(SUM(pi.total_amount), 0) AS total FROM purchase_invoice pi WHERE pi.active = TRUE AND pi.issued_at >= DATE '2026-01-01' AND pi.issued_at < DATE '2026-02-01' LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "total": "236.00"
  }
]
```

**SQL generada**

```sql
SELECT COUNT(*) AS total_facturas FROM public.purchase_invoice AS pi WHERE pi.active = TRUE AND pi.issued_at >= CAST('2026-01-01' AS DATE) AND pi.issued_at < CAST('2026-02-01' AS DATE) LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "total_facturas": "1"
  }
]
```

</details>

<details><summary>TEST-009 — EX=True, VES=0.93</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=0.92942100000000005 -->

**Pregunta**

¿Cuánto se compró a cada proveedor en enero de 2026?

**SQL gold**

```sql
SELECT s.business_name AS proveedor, SUM(pi.total_amount) AS total FROM purchase_invoice pi JOIN supplier s ON s.id = pi.supplier_id WHERE pi.active = TRUE AND pi.issued_at >= DATE '2026-01-01' AND pi.issued_at < DATE '2026-02-01' GROUP BY s.id, s.business_name ORDER BY total DESC LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "proveedor": "Avícola Buen Sabor de Prueba",
    "total": "236.00"
  }
]
```

**SQL generada**

```sql
SELECT s.business_name AS proveedor, COALESCE(SUM(pi.total_amount), 0) AS total_comprado FROM public.purchase_invoice AS pi JOIN public.supplier AS s ON pi.supplier_id = s.id WHERE pi.issued_at >= CAST('2026-01-01' AS DATE) AND pi.issued_at < CAST('2026-02-01' AS DATE) GROUP BY s.business_name ORDER BY total_comprado DESC LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "proveedor": "Avícola Buen Sabor de Prueba",
    "total_comprado": "236.00"
  }
]
```

</details>

<details><summary>TEST-010 — EX=True, VES=1.00</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=1 -->

**Pregunta**

¿Cuánto se pagó por cada medio de pago a proveedores en enero de 2026?

**SQL gold**

```sql
SELECT pt.name AS medio, SUM(pp.amount) AS total FROM purchase_payment pp JOIN payment_type pt ON pt.id = pp.payment_type_id WHERE pp.paid_at >= DATE '2026-01-01' AND pp.paid_at < DATE '2026-02-01' GROUP BY pt.id, pt.name ORDER BY total DESC LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "medio": "Efectivo",
    "total": "100.00"
  }
]
```

**SQL generada**

```sql
SELECT pt.name AS medio_pago, COALESCE(SUM(pp.amount), 0) AS total_pagado FROM public.purchase_payment AS pp JOIN public.purchase_invoice AS pi ON pp.purchase_invoice_id = pi.id JOIN public.payment_type AS pt ON pp.payment_type_id = pt.id WHERE pi.issued_at >= CAST('2026-01-01' AS DATE) AND pi.issued_at < CAST('2026-02-01' AS DATE) GROUP BY pt.name ORDER BY total_pagado DESC LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "medio_pago": "Efectivo",
    "total_pagado": "100.00"
  }
]
```

</details>

<details><summary>TEST-011 — EX=True, VES=1.00</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=1 -->

**Pregunta**

¿Cuánto se gastó por categoría en compras informales durante enero de 2026?

**SQL gold**

```sql
SELECT ip.expense_category, SUM(ip.amount_paid) AS total FROM informal_purchase ip WHERE ip.annulled = FALSE AND ip.date >= DATE '2026-01-01' AND ip.date < DATE '2026-02-01' GROUP BY ip.expense_category ORDER BY total DESC LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "expense_category": "CleaningSupplies",
    "total": "38.00"
  }
]
```

**SQL generada**

```sql
SELECT ip.expense_category AS expense_category, COALESCE(SUM(ip.amount_paid), 0) AS total_gasto FROM public.informal_purchase AS ip WHERE ip.date >= CAST('2026-01-01' AS DATE) AND ip.date < CAST('2026-02-01' AS DATE) AND ip.annulled = FALSE GROUP BY ip.expense_category LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "expense_category": "CleaningSupplies",
    "total_gasto": "38.00"
  }
]
```

</details>

<details><summary>TEST-012 — EX=True, VES=0.99</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=0.99260599999999999 -->

**Pregunta**

¿Cuántas órdenes de compra hubo por estado en enero de 2026?

**SQL gold**

```sql
SELECT po.status, COUNT(*) AS total FROM purchase_order po WHERE po.issued_at >= DATE '2026-01-01' AND po.issued_at < DATE '2026-02-01' GROUP BY po.status ORDER BY total DESC LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "status": "Pending",
    "total": 1
  },
  {
    "status": "FullyReceived",
    "total": 1
  }
]
```

**SQL generada**

```sql
SELECT po.status AS estado, COUNT(*) AS total_ordenes FROM public.purchase_order AS po WHERE po.issued_at >= CAST('2026-01-01' AS DATE) AND po.issued_at < CAST('2026-02-01' AS DATE) GROUP BY po.status LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "estado": "Pending",
    "total_ordenes": "1"
  },
  {
    "estado": "FullyReceived",
    "total_ordenes": "1"
  }
]
```

</details>

<details><summary>TEST-013 — EX=True, VES=0.98</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=0.98328599999999999 -->

**Pregunta**

¿Cuántas unidades recibidas hubo por producto en órdenes de compra de enero de 2026?

**SQL gold**

```sql
SELECT p.name, SUM(poi.quantity_received) AS unidades FROM purchase_order po JOIN purchase_order_item poi ON poi.purchase_order_id = po.id JOIN product p ON p.id = poi.product_id WHERE po.issued_at >= DATE '2026-01-01' AND po.issued_at < DATE '2026-02-01' GROUP BY p.id, p.name ORDER BY unidades DESC LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "name": "Pollo entero de prueba",
    "unidades": "20.00"
  }
]
```

**SQL generada**

```sql
SELECT p.name AS producto, COALESCE(SUM(poi.quantity_received), 0) AS unidades_recibidas FROM public.purchase_order AS po JOIN public.purchase_order_item AS poi ON poi.purchase_order_id = po.id JOIN public.product AS p ON p.id = poi.product_id WHERE po.issued_at >= CAST('2026-01-01' AS DATE) AND po.issued_at < CAST('2026-02-01' AS DATE) GROUP BY p.name ORDER BY unidades_recibidas DESC LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "producto": "Pollo entero de prueba",
    "unidades_recibidas": "20.00"
  }
]
```

</details>

<details><summary>TEST-014 — EX=True, VES=0.98</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=0.981074 -->

**Pregunta**

¿Qué facturas de compra activas tienen saldo pendiente en enero de 2026? Indica el proveedor, la serie, el número y el saldo pendiente de cada factura.

**SQL gold**

```sql
SELECT s.business_name AS proveedor, pi.series, pi.number, pi.total_amount - COALESCE(SUM(pp.amount), 0) AS saldo_pendiente FROM purchase_invoice pi JOIN supplier s ON s.id = pi.supplier_id LEFT JOIN purchase_payment pp ON pp.purchase_invoice_id = pi.id WHERE pi.active = TRUE AND pi.issued_at >= DATE '2026-01-01' AND pi.issued_at < DATE '2026-02-01' GROUP BY s.id, s.business_name, pi.id, pi.series, pi.number, pi.total_amount HAVING pi.total_amount - COALESCE(SUM(pp.amount), 0) > 0 ORDER BY saldo_pendiente DESC LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "proveedor": "Avícola Buen Sabor de Prueba",
    "series": "F026",
    "number": 990001,
    "saldo_pendiente": "136.00"
  }
]
```

**SQL generada**

```sql
SELECT s.business_name AS proveedor, pi.series AS series, pi.number AS number, (pi.total_amount - COALESCE(SUM(pp.amount), 0)) AS saldo_pendiente FROM public.purchase_invoice AS pi JOIN public.supplier AS s ON pi.supplier_id = s.id JOIN public.purchase_payment AS pp ON pp.purchase_invoice_id = pi.id WHERE pi.active = TRUE AND pi.issued_at >= CAST('2026-01-01' AS DATE) AND pi.issued_at < CAST('2026-02-01' AS DATE) GROUP BY s.business_name, pi.series, pi.number, pi.total_amount HAVING (pi.total_amount - COALESCE(SUM(pp.amount), 0)) > 0 LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "proveedor": "Avícola Buen Sabor de Prueba",
    "series": "F026",
    "number": "990001",
    "saldo_pendiente": "136.00"
  }
]
```

</details>

<details><summary>TEST-015 — EX=True, VES=1.00</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=1 -->

**Pregunta**

¿Cuál fue el total de egresos de caja en enero de 2026?

**SQL gold**

```sql
SELECT COALESCE(SUM(cm.amount), 0) AS total FROM cash_movement cm WHERE cm.type = 'EXPENSE' AND cm.created_at >= DATE '2026-01-01' AND cm.created_at < DATE '2026-02-01' LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "total": "45.00"
  }
]
```

**SQL generada**

```sql
SELECT SUM(cm.amount) AS total_egresos FROM public.cash_movement AS cm WHERE cm.type = 'EXPENSE' AND cm.created_at >= CAST('2026-01-01' AS DATE) AND cm.created_at < CAST('2026-02-01' AS DATE) LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "total_egresos": "45.00"
  }
]
```

</details>

<details><summary>TEST-016 — EX=False, VES=0.00</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=false ves=0 -->

**Pregunta**

¿Cuál fue el total de ingresos registrados en caja en enero de 2026?

**SQL gold**

```sql
SELECT COALESCE(SUM(cm.amount), 0) AS total FROM cash_movement cm WHERE cm.type = 'INCOME' AND cm.created_at >= DATE '2026-01-01' AND cm.created_at < DATE '2026-02-01' LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "total": "120.00"
  }
]
```

**SQL generada**

```sql
SELECT COALESCE(SUM(cs.sales_cash), 0) AS total_ingresos_caja FROM public.cash_session AS cs WHERE cs.status = 'CLOSED' AND cs.closed_at >= CAST('2026-01-01' AS DATE) AND cs.closed_at < CAST('2026-02-01' AS DATE) LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "total_ingresos_caja": "850.00"
  }
]
```

</details>

<details><summary>TEST-017 — EX=True, VES=0.99</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=0.99117200000000005 -->

**Pregunta**

¿Cuántas sesiones cerradas tuvo cada caja durante enero de 2026?

**SQL gold**

```sql
SELECT cr.name AS caja, COUNT(*) AS sesiones FROM cash_session cs JOIN cash_register cr ON cr.id = cs.cash_register_id WHERE cs.status = 'CLOSED' AND cs.closed_at >= DATE '2026-01-01' AND cs.closed_at < DATE '2026-02-01' GROUP BY cr.id, cr.name ORDER BY sesiones DESC LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "caja": "Caja de Prueba",
    "sesiones": 1
  }
]
```

**SQL generada**

```sql
SELECT cr.name AS caja, COUNT(cs.id) AS sesiones_cerradas FROM public.cash_session AS cs JOIN public.cash_register AS cr ON cs.cash_register_id = cr.id WHERE cs.status = 'CLOSED' AND cs.closed_at >= CAST('2026-01-01' AS DATE) AND cs.closed_at < CAST('2026-02-01' AS DATE) GROUP BY cr.name ORDER BY caja LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "caja": "Caja de Prueba",
    "sesiones_cerradas": "1"
  }
]
```

</details>

<details><summary>TEST-018 — EX=True, VES=0.97</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=0.97065000000000001 -->

**Pregunta**

¿Cuánto se registró en ventas en efectivo y otros medios, desglosado por caja, en las sesiones cerradas durante enero de 2026?

**SQL gold**

```sql
SELECT cr.name AS caja, SUM(cs.sales_cash) AS ventas_efectivo, SUM(cs.sales_other) AS ventas_otros FROM cash_session cs JOIN cash_register cr ON cr.id = cs.cash_register_id WHERE cs.status = 'CLOSED' AND cs.closed_at >= DATE '2026-01-01' AND cs.closed_at < DATE '2026-02-01' GROUP BY cr.id, cr.name ORDER BY caja LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "caja": "Caja de Prueba",
    "ventas_efectivo": "850.00",
    "ventas_otros": "420.00"
  }
]
```

**SQL generada**

```sql
SELECT cr.name AS caja, COALESCE(SUM(cs.sales_cash), 0) AS total_efectivo, COALESCE(SUM(cs.sales_other), 0) AS total_otros FROM public.cash_session AS cs JOIN public.cash_register AS cr ON cs.cash_register_id = cr.id WHERE cs.status = 'CLOSED' AND cs.closed_at >= CAST('2026-01-01' AS DATE) AND cs.closed_at < CAST('2026-02-01' AS DATE) GROUP BY cr.name ORDER BY caja LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "caja": "Caja de Prueba",
    "total_efectivo": "850.00",
    "total_otros": "420.00"
  }
]
```

</details>

<details><summary>TEST-019 — EX=True, VES=0.96</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=0.95643999999999996 -->

**Pregunta**

¿Cuál fue la suma de las diferencias de cierre de las sesiones cerradas en enero de 2026?

**SQL gold**

```sql
SELECT COALESCE(SUM(cs.difference), 0) AS diferencia FROM cash_session cs WHERE cs.status = 'CLOSED' AND cs.closed_at >= DATE '2026-01-01' AND cs.closed_at < DATE '2026-02-01' LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "diferencia": "-5.00"
  }
]
```

**SQL generada**

```sql
SELECT COALESCE(SUM(cs.difference), 0) AS suma_diferencias FROM public.cash_session AS cs WHERE cs.status = 'CLOSED' AND cs.closed_at >= CAST('2026-01-01' AS DATE) AND cs.closed_at < CAST('2026-02-01' AS DATE) LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "suma_diferencias": "-5.00"
  }
]
```

</details>

<details><summary>TEST-020 — EX=True, VES=1.00</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=1 -->

**Pregunta**

¿Cuánto dinero se movió por tipo de movimiento de caja en enero de 2026?

**SQL gold**

```sql
SELECT cm.type, SUM(cm.amount) AS total FROM cash_movement cm WHERE cm.created_at >= DATE '2026-01-01' AND cm.created_at < DATE '2026-02-01' GROUP BY cm.type ORDER BY total DESC LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "type": "INCOME",
    "total": "120.00"
  },
  {
    "type": "EXPENSE",
    "total": "45.00"
  }
]
```

**SQL generada**

```sql
SELECT cm.type AS tipo_movimiento, COALESCE(SUM(cm.amount), 0) AS total_monto FROM public.cash_movement AS cm WHERE cm.created_at >= CAST('2026-01-01' AS DATE) AND cm.created_at < CAST('2026-02-01' AS DATE) GROUP BY cm.type LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "tipo_movimiento": "INCOME",
    "total_monto": "120.00"
  },
  {
    "tipo_movimiento": "EXPENSE",
    "total_monto": "45.00"
  }
]
```

</details>

<details><summary>TEST-021 — EX=True, VES=0.94</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=0.93660500000000002 -->

**Pregunta**

¿Cuál fue el importe de los egresos manuales de caja, desglosado por caja registradora, en enero de 2026?

**SQL gold**

```sql
SELECT cr.name AS caja, SUM(cm.amount) AS egresos FROM cash_movement cm JOIN cash_session cs ON cs.id = cm.session_id JOIN cash_register cr ON cr.id = cs.cash_register_id WHERE cm.type = 'EXPENSE' AND cm.created_at >= DATE '2026-01-01' AND cm.created_at < DATE '2026-02-01' GROUP BY cr.id, cr.name ORDER BY egresos DESC LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "caja": "Caja de Prueba",
    "egresos": "45.00"
  }
]
```

**SQL generada**

```sql
SELECT cr.name AS caja_registradora, COALESCE(SUM(cm.amount), 0) AS total_egresos FROM public.cash_movement AS cm JOIN public.cash_session AS cs ON cm.session_id = cs.id JOIN public.cash_register AS cr ON cs.cash_register_id = cr.id WHERE cm.type = 'EXPENSE' AND cm.created_at >= CAST('2026-01-01' AS DATE) AND cm.created_at < CAST('2026-02-01' AS DATE) GROUP BY cr.name ORDER BY caja_registradora LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "caja_registradora": "Caja de Prueba",
    "total_egresos": "45.00"
  }
]
```

</details>

<details><summary>TEST-022 — EX=True, VES=1.00</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=1 -->

**Pregunta**

¿Cuántos movimientos y qué cantidad hubo por tipo de movimiento de inventario en enero de 2026?

**SQL gold**

```sql
SELECT im.movement_type, COUNT(*) AS movimientos, SUM(im.quantity) AS cantidad FROM inventory_movement im WHERE im.moved_at >= DATE '2026-01-01' AND im.moved_at < DATE '2026-02-01' GROUP BY im.movement_type ORDER BY movimientos DESC LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "movement_type": "Purchase",
    "movimientos": 1,
    "cantidad": "20.00"
  },
  {
    "movement_type": "Sale",
    "movimientos": 1,
    "cantidad": "2.00"
  },
  {
    "movement_type": "Shrinkage",
    "movimientos": 1,
    "cantidad": "1.00"
  },
  {
    "movement_type": "Adjustment",
    "movimientos": 1,
    "cantidad": "3.00"
  }
]
```

**SQL generada**

```sql
SELECT im.movement_type AS tipo_movimiento, COUNT(*) AS cantidad_movimientos, COALESCE(SUM(im.quantity), 0) AS total_cantidad FROM public.inventory_movement AS im WHERE im.moved_at >= CAST('2026-01-01' AS DATE) AND im.moved_at < CAST('2026-02-01' AS DATE) GROUP BY im.movement_type LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "tipo_movimiento": "Purchase",
    "cantidad_movimientos": "1",
    "total_cantidad": "20.00"
  },
  {
    "tipo_movimiento": "Sale",
    "cantidad_movimientos": "1",
    "total_cantidad": "2.00"
  },
  {
    "tipo_movimiento": "Shrinkage",
    "cantidad_movimientos": "1",
    "total_cantidad": "1.00"
  },
  {
    "tipo_movimiento": "Adjustment",
    "cantidad_movimientos": "1",
    "total_cantidad": "3.00"
  }
]
```

</details>

<details><summary>TEST-023 — EX=True, VES=1.00</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=1 -->

**Pregunta**

¿Qué productos tuvieron salidas por venta y cuántas unidades en enero de 2026?

**SQL gold**

```sql
SELECT p.name, SUM(im.quantity) AS cantidad FROM inventory_movement im JOIN product p ON p.id = im.product_id WHERE im.movement_type = 'Sale' AND im.moved_at >= DATE '2026-01-01' AND im.moved_at < DATE '2026-02-01' GROUP BY p.id, p.name ORDER BY cantidad DESC LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "name": "Pollo a la brasa de prueba",
    "cantidad": "2.00"
  }
]
```

**SQL generada**

```sql
SELECT p.name AS producto, SUM(im.quantity) AS unidades FROM public.inventory_movement AS im JOIN public.product AS p ON im.product_id = p.id WHERE im.movement_type = 'Sale' AND im.moved_at >= CAST('2026-01-01' AS DATE) AND im.moved_at < CAST('2026-02-01' AS DATE) GROUP BY p.name ORDER BY unidades DESC LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "producto": "Pollo a la brasa de prueba",
    "unidades": "2.00"
  }
]
```

</details>

<details><summary>TEST-024 — EX=True, VES=0.98</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=0.97822600000000004 -->

**Pregunta**

¿Qué productos tuvieron mermas y qué cantidad en enero de 2026?

**SQL gold**

```sql
SELECT p.name, SUM(im.quantity) AS cantidad FROM inventory_movement im JOIN product p ON p.id = im.product_id WHERE im.movement_type = 'Shrinkage' AND im.moved_at >= DATE '2026-01-01' AND im.moved_at < DATE '2026-02-01' GROUP BY p.id, p.name ORDER BY cantidad DESC LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "name": "Pollo entero de prueba",
    "cantidad": "1.00"
  }
]
```

**SQL generada**

```sql
SELECT p.name AS name, SUM(im.quantity) AS total_merma FROM public.inventory_movement AS im JOIN public.product AS p ON im.product_id = p.id WHERE im.movement_type = 'Shrinkage' AND im.moved_at >= CAST('2026-01-01' AS DATE) AND im.moved_at < CAST('2026-02-01' AS DATE) GROUP BY p.name LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "name": "Pollo entero de prueba",
    "total_merma": "1.00"
  }
]
```

</details>

<details><summary>TEST-025 — EX=True, VES=1.00</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=1 -->

**Pregunta**

¿Qué insumos ingresaron por compras y en qué cantidad durante enero de 2026?

**SQL gold**

```sql
SELECT p.name, SUM(im.quantity) AS cantidad FROM inventory_movement im JOIN product p ON p.id = im.product_id WHERE im.movement_type = 'Purchase' AND im.moved_at >= DATE '2026-01-01' AND im.moved_at < DATE '2026-02-01' GROUP BY p.id, p.name ORDER BY cantidad DESC LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "name": "Pollo entero de prueba",
    "cantidad": "20.00"
  }
]
```

**SQL generada**

```sql
SELECT p.name AS producto, COALESCE(SUM(im.quantity), 0) AS cantidad_ingresada FROM public.inventory_movement AS im JOIN public.product AS p ON im.product_id = p.id WHERE im.movement_type = 'Purchase' AND im.moved_at >= CAST('2026-01-01' AS DATE) AND im.moved_at < CAST('2026-02-01' AS DATE) GROUP BY p.name ORDER BY cantidad_ingresada DESC LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "producto": "Pollo entero de prueba",
    "cantidad_ingresada": "20.00"
  }
]
```

</details>

<details><summary>TEST-026 — EX=True, VES=1.00</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=1 -->

**Pregunta**

¿Cuántas transformaciones no anuladas hubo en enero de 2026?

**SQL gold**

```sql
SELECT COUNT(*) AS total FROM transformation t WHERE t.annulled = FALSE AND t.date >= DATE '2026-01-01' AND t.date < DATE '2026-02-01' LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "total": 1
  }
]
```

**SQL generada**

```sql
SELECT COUNT(*) AS total_transformaciones FROM public.transformation AS t WHERE t.annulled = FALSE AND t.date >= CAST('2026-01-01' AS DATE) AND t.date < CAST('2026-02-01' AS DATE) LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "total_transformaciones": "1"
  }
]
```

</details>

<details><summary>TEST-027 — EX=True, VES=0.98</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=0.98463500000000004 -->

**Pregunta**

¿Qué cantidades de tipo Consumo y Producido hubo en transformaciones no anuladas durante enero de 2026?

**SQL gold**

```sql
SELECT ti.item_type, SUM(ti.quantity) AS cantidad FROM transformation t JOIN transformation_item ti ON ti.transformation_id = t.id WHERE t.annulled = FALSE AND t.date >= DATE '2026-01-01' AND t.date < DATE '2026-02-01' GROUP BY ti.item_type ORDER BY ti.item_type LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "item_type": "Consumo",
    "cantidad": "5.00"
  },
  {
    "item_type": "Producido",
    "cantidad": "2.00"
  }
]
```

**SQL generada**

```sql
SELECT ti.item_type AS tipo, COALESCE(SUM(ti.quantity), 0) AS total_cantidad FROM public.transformation_item AS ti JOIN public.transformation AS t ON ti.transformation_id = t.id WHERE t.annulled = FALSE AND t.date >= CAST('2026-01-01' AS DATE) AND t.date < CAST('2026-02-01' AS DATE) AND ti.item_type IN ('Consumo', 'Producido') GROUP BY ti.item_type LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "tipo": "Consumo",
    "total_cantidad": "5.00"
  },
  {
    "tipo": "Producido",
    "total_cantidad": "2.00"
  }
]
```

</details>

<details><summary>TEST-028 — EX=True, VES=1.00</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=1 -->

**Pregunta**

¿Qué productos tuvieron ajustes de inventario y en qué cantidad en enero de 2026?

**SQL gold**

```sql
SELECT p.name, SUM(im.quantity) AS cantidad FROM inventory_movement im JOIN product p ON p.id = im.product_id WHERE im.movement_type = 'Adjustment' AND im.moved_at >= DATE '2026-01-01' AND im.moved_at < DATE '2026-02-01' GROUP BY p.id, p.name ORDER BY cantidad DESC LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "name": "Pollo entero de prueba",
    "cantidad": "3.00"
  }
]
```

**SQL generada**

```sql
SELECT p.name AS producto, COALESCE(SUM(im.quantity), 0) AS cantidad_ajustada FROM public.inventory_movement AS im JOIN public.product AS p ON im.product_id = p.id WHERE im.movement_type = 'Adjustment' AND im.moved_at >= CAST('2026-01-01' AS DATE) AND im.moved_at < CAST('2026-02-01' AS DATE) GROUP BY p.name ORDER BY cantidad_ajustada DESC LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "producto": "Pollo entero de prueba",
    "cantidad_ajustada": "3.00"
  }
]
```

</details>

<details><summary>TEST-029 — EX=True, VES=0.82</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=0.82394699999999998 -->

**Pregunta**

¿Cuánto sumaron el debe y el haber de los asientos registrados en enero de 2026?

**SQL gold**

```sql
SELECT COALESCE(SUM(jed.debit), 0) AS total_debe, COALESCE(SUM(jed.credit), 0) AS total_haber FROM journal_entry je JOIN journal_entry_detail jed ON jed.entry_id = je.id WHERE je.status = TRUE AND je.entry_date >= DATE '2026-01-01' AND je.entry_date < DATE '2026-02-01' LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "total_debe": "100.00",
    "total_haber": "100.00"
  }
]
```

**SQL generada**

```sql
SELECT COALESCE(SUM(jed.debit), 0) AS total_debe, COALESCE(SUM(jed.credit), 0) AS total_haber FROM public.journal_entry AS je JOIN public.journal_entry_detail AS jed ON jed.entry_id = je.id WHERE (je.entry_date >= CAST('2026-01-01' AS DATE) AND je.entry_date < CAST('2026-02-01' AS DATE)) AND je.status = TRUE LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "total_debe": "100.00",
    "total_haber": "100.00"
  }
]
```

</details>

<details><summary>TEST-030 — EX=True, VES=1.00</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=1 -->

**Pregunta**

¿Cuál fue el saldo neto por cuenta contable en enero de 2026?

**SQL gold**

```sql
SELECT aa.code, aa.name, SUM(jed.debit) - SUM(jed.credit) AS saldo FROM journal_entry je JOIN journal_entry_detail jed ON jed.entry_id = je.id JOIN accounting_account aa ON aa.id = jed.account_id WHERE je.status = TRUE AND je.entry_date >= DATE '2026-01-01' AND je.entry_date < DATE '2026-02-01' GROUP BY aa.id, aa.code, aa.name ORDER BY aa.code LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "code": "104",
    "name": "Bancos - Cuentas Corrientes",
    "saldo": "-100.00"
  },
  {
    "code": "421",
    "name": "Cuentas por Pagar Comerciales - Terceros",
    "saldo": "100.00"
  }
]
```

**SQL generada**

```sql
SELECT aa.code AS cuenta_codigo, aa.name AS cuenta_nombre, COALESCE(SUM(jed.debit), 0) - COALESCE(SUM(jed.credit), 0) AS saldo_neto FROM public.journal_entry AS je JOIN public.journal_entry_detail AS jed ON jed.entry_id = je.id JOIN public.accounting_account AS aa ON jed.account_id = aa.id WHERE (je.entry_date >= CAST('2026-01-01' AS DATE) AND je.entry_date < CAST('2026-02-01' AS DATE)) AND je.status = TRUE GROUP BY aa.code, aa.name ORDER BY cuenta_codigo LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "cuenta_codigo": "104",
    "cuenta_nombre": "Bancos - Cuentas Corrientes",
    "saldo_neto": "-100.00"
  },
  {
    "cuenta_codigo": "421",
    "cuenta_nombre": "Cuentas por Pagar Comerciales - Terceros",
    "saldo_neto": "100.00"
  }
]
```

</details>

<details><summary>TEST-031 — EX=True, VES=1.00</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=1 -->

**Pregunta**

¿Cuántos asientos registrados hubo por diario en enero de 2026?

**SQL gold**

```sql
SELECT je.book, COUNT(*) AS total FROM journal_entry je WHERE je.status = TRUE AND je.entry_date >= DATE '2026-01-01' AND je.entry_date < DATE '2026-02-01' GROUP BY je.book ORDER BY total DESC LIMIT 50
```

**Respuesta SQL gold**

```json
[]
```

**SQL generada**

```sql
SELECT je.book AS book, COUNT(*) AS total_asientos FROM public.journal_entry AS je WHERE (je.entry_date >= CAST('2026-01-01' AS DATE) AND je.entry_date < CAST('2026-02-01' AS DATE)) AND je.status = TRUE GROUP BY je.book LIMIT 50
```

**Respuesta SQL generada**

```json
[]
```

</details>

<details><summary>TEST-032 — EX=True, VES=1.00</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=1 -->

**Pregunta**

¿Qué asientos registrados no cuadraron entre debe y haber en enero de 2026? Indica el código, la fecha, el total al debe y el total al haber de cada asiento.

**SQL gold**

```sql
SELECT je.code, je.entry_date, SUM(jed.debit) AS total_debe, SUM(jed.credit) AS total_haber FROM journal_entry je JOIN journal_entry_detail jed ON jed.entry_id = je.id WHERE je.status = TRUE AND je.entry_date >= DATE '2026-01-01' AND je.entry_date < DATE '2026-02-01' GROUP BY je.id, je.code, je.entry_date HAVING ABS(SUM(jed.debit) - SUM(jed.credit)) > 0.01 ORDER BY je.entry_date DESC LIMIT 50
```

**Respuesta SQL gold**

```json
[]
```

**SQL generada**

```sql
SELECT je.code AS code, je.entry_date AS entry_date, SUM(jed.debit) AS total_debe, SUM(jed.credit) AS total_haber FROM public.journal_entry AS je JOIN public.journal_entry_detail AS jed ON jed.entry_id = je.id WHERE (je.entry_date >= CAST('2026-01-01' AS DATE) AND je.entry_date < CAST('2026-02-01' AS DATE)) AND je.status = TRUE GROUP BY je.id, je.code, je.entry_date HAVING ABS(SUM(jed.debit) - SUM(jed.credit)) > 0.01 LIMIT 50
```

**Respuesta SQL generada**

```json
[]
```

</details>

<details><summary>TEST-033 — EX=True, VES=1.00</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=0.99837200000000004 -->

**Pregunta**

¿Cuál fue el saldo neto del elemento contable 1 en enero de 2026?

**SQL gold**

```sql
SELECT COALESCE(SUM(jed.debit), 0) - COALESCE(SUM(jed.credit), 0) AS saldo FROM journal_entry je JOIN journal_entry_detail jed ON jed.entry_id = je.id JOIN accounting_account aa ON aa.id = jed.account_id WHERE je.status = TRUE AND aa.code LIKE '1%' AND je.entry_date >= DATE '2026-01-01' AND je.entry_date < DATE '2026-02-01' LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "saldo": "0"
  }
]
```

**SQL generada**

```sql
SELECT COALESCE(SUM(jed.debit), 0) - COALESCE(SUM(jed.credit), 0) AS saldo_neto FROM public.journal_entry_detail AS jed JOIN public.journal_entry AS je ON jed.entry_id = je.id JOIN public.accounting_account AS aa ON jed.account_id = aa.id WHERE (aa.code LIKE '1%' AND je.entry_date >= CAST('2026-01-01' AS DATE) AND je.entry_date < CAST('2026-02-01' AS DATE)) AND je.status = TRUE LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "saldo_neto": "0"
  }
]
```

</details>

<details><summary>TEST-034 — EX=True, VES=0.99</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=0.989649 -->

**Pregunta**

¿Cuánto sumaron el debe y el haber por tipo de cuenta en enero de 2026?

**SQL gold**

```sql
SELECT aa.type, SUM(jed.debit) AS total_debe, SUM(jed.credit) AS total_haber FROM journal_entry je JOIN journal_entry_detail jed ON jed.entry_id = je.id JOIN accounting_account aa ON aa.id = jed.account_id WHERE je.status = TRUE AND je.entry_date >= DATE '2026-01-01' AND je.entry_date < DATE '2026-02-01' GROUP BY aa.type ORDER BY aa.type LIMIT 50
```

**Respuesta SQL gold**

```json
[]
```

**SQL generada**

```sql
SELECT aa.type AS tipo_cuenta, COALESCE(SUM(jed.debit), 0) AS total_debe, COALESCE(SUM(jed.credit), 0) AS total_haber FROM public.journal_entry_detail AS jed JOIN public.journal_entry AS je ON jed.entry_id = je.id JOIN public.accounting_account AS aa ON jed.account_id = aa.id WHERE (je.entry_date >= CAST('2026-01-01' AS DATE) AND je.entry_date < CAST('2026-02-01' AS DATE)) AND je.status = TRUE GROUP BY aa.type LIMIT 50
```

**Respuesta SQL generada**

```json
[]
```

</details>

<details><summary>TEST-035 — EX=True, VES=0.99</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=0.98686399999999996 -->

**Pregunta**

¿Cuántos periodos contables con estado abierto estuvieron vigentes en algún momento de enero de 2026?

**SQL gold**

```sql
SELECT COUNT(*) AS total FROM accounting_period ap WHERE ap.status = 'OPEN' AND ap.start_date < DATE '2026-02-01' AND ap.end_date >= DATE '2026-01-01' LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "total": 1
  }
]
```

**SQL generada**

```sql
SELECT COUNT(*) AS periodos_abiertos FROM public.accounting_period AS ap WHERE ap.status = 'OPEN' AND ap.start_date < CAST('2026-02-01' AS DATE) AND ap.end_date >= CAST('2026-01-01' AS DATE) LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "periodos_abiertos": "1"
  }
]
```

</details>

<details><summary>TEST-036 — EX=True, VES=0.98</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=0.97585500000000003 -->

**Pregunta**

¿Cuál fue el importe total de los comprobantes emitidos en febrero de 2026?

**SQL gold**

```sql
SELECT COALESCE(SUM(si.total_amount), 0) AS total FROM sales_invoice si WHERE si.status = 'Issued' AND si.issued_at >= DATE '2026-02-01' AND si.issued_at < DATE '2026-03-01' LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "total": "165.00"
  }
]
```

**SQL generada**

```sql
SELECT COALESCE(SUM(si.total_amount), 0) AS total_importe FROM public.sales_invoice AS si WHERE si.issued_at >= CAST('2026-02-01' AS DATE) AND si.issued_at < CAST('2026-03-01' AS DATE) LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "total_importe": "165.00"
  }
]
```

</details>

<details><summary>TEST-037 — EX=True, VES=1.00</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=0.99951699999999999 -->

**Pregunta**

¿Cuánto se facturó por cada tipo de comprobante en febrero de 2026?

**SQL gold**

```sql
SELECT si.voucher_type, SUM(si.total_amount) AS total FROM sales_invoice si WHERE si.status = 'Issued' AND si.issued_at >= DATE '2026-02-01' AND si.issued_at < DATE '2026-03-01' GROUP BY si.voucher_type ORDER BY total DESC LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "voucher_type": "Boleta",
    "total": "110.00"
  },
  {
    "voucher_type": "Factura",
    "total": "55.00"
  }
]
```

**SQL generada**

```sql
SELECT si.voucher_type AS tipo_comprobante, COALESCE(SUM(si.total_amount), 0) AS total_facturado FROM public.sales_invoice AS si WHERE si.issued_at >= CAST('2026-02-01' AS DATE) AND si.issued_at < CAST('2026-03-01' AS DATE) GROUP BY si.voucher_type LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "tipo_comprobante": "Boleta",
    "total_facturado": "110.00"
  },
  {
    "tipo_comprobante": "Factura",
    "total_facturado": "55.00"
  }
]
```

</details>

<details><summary>TEST-038 — EX=True, VES=1.00</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=1 -->

**Pregunta**

¿Cuánto se cobró por cada medio de pago en febrero de 2026?

**SQL gold**

```sql
SELECT pt.name AS medio, SUM(sp.amount) AS total FROM sales_payment sp JOIN payment_type pt ON pt.id = sp.payment_type_id WHERE sp.paid_at >= DATE '2026-02-01' AND sp.paid_at < DATE '2026-03-01' GROUP BY pt.id, pt.name ORDER BY total DESC LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "medio": "Tarjeta",
    "total": "95.00"
  },
  {
    "medio": "Efectivo",
    "total": "70.00"
  }
]
```

**SQL generada**

```sql
SELECT pt.name AS medio_pago, COALESCE(SUM(sp.amount), 0) AS total_cobrado FROM public.sales_payment AS sp JOIN public.payment_type AS pt ON sp.payment_type_id = pt.id WHERE sp.paid_at >= CAST('2026-02-01' AS DATE) AND sp.paid_at < CAST('2026-03-01' AS DATE) GROUP BY pt.name ORDER BY total_cobrado DESC LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "medio_pago": "Tarjeta",
    "total_cobrado": "95.00"
  },
  {
    "medio_pago": "Efectivo",
    "total_cobrado": "70.00"
  }
]
```

</details>

<details><summary>TEST-039 — EX=True, VES=0.99</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=0.99318300000000004 -->

**Pregunta**

¿Cuántos pedidos cerrados para llevar hubo en febrero de 2026?

**SQL gold**

```sql
SELECT COUNT(*) AS total FROM sales_order so WHERE so.order_type = 'Llevar' AND so.status = 'Closed' AND so.ordered_at >= DATE '2026-02-01' AND so.ordered_at < DATE '2026-03-01' LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "total": 1
  }
]
```

**SQL generada**

```sql
SELECT COUNT(*) AS total_pedidos FROM public.sales_order AS so WHERE so.order_type = 'Llevar' AND so.status = 'Closed' AND so.ordered_at >= CAST('2026-02-01' AS DATE) AND so.ordered_at < CAST('2026-03-01' AS DATE) LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "total_pedidos": "1"
  }
]
```

</details>

<details><summary>TEST-040 — EX=True, VES=1.00</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=1 -->

**Pregunta**

¿Qué productos vendieron más unidades en pedidos cerrados durante febrero de 2026?

**SQL gold**

```sql
SELECT p.name, SUM(oi.quantity) AS unidades FROM sales_order so JOIN order_item oi ON oi.order_id = so.id JOIN product p ON p.id = oi.product_id WHERE so.status = 'Closed' AND p.sellable = TRUE AND so.ordered_at >= DATE '2026-02-01' AND so.ordered_at < DATE '2026-03-01' GROUP BY p.id, p.name ORDER BY unidades DESC LIMIT 5
```

**Respuesta SQL gold**

```json
[
  {
    "name": "Pollo a la brasa de prueba",
    "unidades": 3
  }
]
```

**SQL generada**

```sql
SELECT c.name AS producto, SUM(b.quantity) AS unidades_vendidas FROM public.sales_order AS a JOIN public.order_item AS b ON b.order_id = a.id JOIN public.product AS c ON c.id = b.product_id WHERE a.status = 'Closed' AND a.ordered_at >= CAST('2026-02-01' AS DATE) AND a.ordered_at < CAST('2026-03-01' AS DATE) GROUP BY c.name ORDER BY unidades_vendidas DESC LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "producto": "Pollo a la brasa de prueba",
    "unidades_vendidas": "3"
  }
]
```

</details>

<details><summary>TEST-041 — EX=True, VES=0.99</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=0.99423300000000003 -->

**Pregunta**

¿Cuál fue el total vendido por canal de pedido en febrero de 2026?

**SQL gold**

```sql
SELECT so.order_type, SUM(oi.subtotal) AS total FROM sales_order so JOIN order_item oi ON oi.order_id = so.id WHERE so.status = 'Closed' AND so.ordered_at >= DATE '2026-02-01' AND so.ordered_at < DATE '2026-03-01' GROUP BY so.order_type ORDER BY total DESC LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "order_type": "Mesa",
    "total": "110.00"
  },
  {
    "order_type": "Llevar",
    "total": "55.00"
  }
]
```

**SQL generada**

```sql
SELECT so.order_type AS canal_pedido, SUM(si.total_amount) AS total_vendido FROM public.sales_invoice AS si JOIN public.sales_order AS so ON si.order_id = so.id WHERE si.issued_at >= CAST('2026-02-01' AS DATE) AND si.issued_at < CAST('2026-03-01' AS DATE) GROUP BY so.order_type LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "canal_pedido": "Llevar",
    "total_vendido": "55.00"
  },
  {
    "canal_pedido": "Mesa",
    "total_vendido": "110.00"
  }
]
```

</details>

<details><summary>TEST-042 — EX=True, VES=0.94</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=0.93564599999999998 -->

**Pregunta**

¿Cuántos pedidos cerrados se atendieron en cada mesa durante febrero de 2026?

**SQL gold**

```sql
SELECT dt.number AS mesa, COUNT(DISTINCT so.id) AS pedidos FROM sales_order so JOIN order_table ot ON ot.order_id = so.id JOIN dining_table dt ON dt.id = ot.table_id WHERE so.status = 'Closed' AND so.order_type = 'Mesa' AND so.ordered_at >= DATE '2026-02-01' AND so.ordered_at < DATE '2026-03-01' GROUP BY dt.id, dt.number ORDER BY dt.number LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "mesa": 99,
    "pedidos": 1
  }
]
```

**SQL generada**

```sql
SELECT dt.number AS mesa, COUNT(*) AS pedidos_cerrados FROM public.sales_order AS so JOIN public.order_table AS ot ON ot.order_id = so.id JOIN public.dining_table AS dt ON dt.id = ot.table_id WHERE so.status = 'Closed' AND so.ordered_at >= CAST('2026-02-01' AS DATE) AND so.ordered_at < CAST('2026-03-01' AS DATE) GROUP BY dt.number ORDER BY mesa LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "mesa": "99",
    "pedidos_cerrados": "1"
  }
]
```

</details>

<details><summary>TEST-043 — EX=False, VES=0.00</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=false ves=0 -->

**Pregunta**

¿Cuál fue el total de facturas de compra activas en febrero de 2026?

**SQL gold**

```sql
SELECT COALESCE(SUM(pi.total_amount), 0) AS total FROM purchase_invoice pi WHERE pi.active = TRUE AND pi.issued_at >= DATE '2026-02-01' AND pi.issued_at < DATE '2026-03-01' LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "total": "236.00"
  }
]
```

**SQL generada**

```sql
SELECT COUNT(*) AS total_facturas FROM public.purchase_invoice AS pi WHERE pi.active = TRUE AND pi.issued_at >= CAST('2026-02-01' AS DATE) AND pi.issued_at < CAST('2026-03-01' AS DATE) LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "total_facturas": "1"
  }
]
```

</details>

<details><summary>TEST-044 — EX=True, VES=0.99</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=0.98624699999999998 -->

**Pregunta**

¿Cuánto se compró a cada proveedor en febrero de 2026?

**SQL gold**

```sql
SELECT s.business_name AS proveedor, SUM(pi.total_amount) AS total FROM purchase_invoice pi JOIN supplier s ON s.id = pi.supplier_id WHERE pi.active = TRUE AND pi.issued_at >= DATE '2026-02-01' AND pi.issued_at < DATE '2026-03-01' GROUP BY s.id, s.business_name ORDER BY total DESC LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "proveedor": "Avícola Buen Sabor de Prueba",
    "total": "236.00"
  }
]
```

**SQL generada**

```sql
SELECT s.business_name AS business_name, COALESCE(SUM(pi.total_amount), 0) AS total_comprado FROM public.purchase_invoice AS pi JOIN public.supplier AS s ON pi.supplier_id = s.id WHERE pi.issued_at >= CAST('2026-02-01' AS DATE) AND pi.issued_at < CAST('2026-03-01' AS DATE) GROUP BY s.business_name LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "business_name": "Avícola Buen Sabor de Prueba",
    "total_comprado": "236.00"
  }
]
```

</details>

<details><summary>TEST-045 — EX=True, VES=1.00</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=1 -->

**Pregunta**

¿Cuánto se pagó por cada medio de pago a proveedores en febrero de 2026?

**SQL gold**

```sql
SELECT pt.name AS medio, SUM(pp.amount) AS total FROM purchase_payment pp JOIN payment_type pt ON pt.id = pp.payment_type_id WHERE pp.paid_at >= DATE '2026-02-01' AND pp.paid_at < DATE '2026-03-01' GROUP BY pt.id, pt.name ORDER BY total DESC LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "medio": "Efectivo",
    "total": "100.00"
  }
]
```

**SQL generada**

```sql
SELECT pt.name AS medio_pago, COALESCE(SUM(pp.amount), 0) AS total_pagado FROM public.purchase_payment AS pp JOIN public.purchase_invoice AS pi ON pp.purchase_invoice_id = pi.id JOIN public.payment_type AS pt ON pp.payment_type_id = pt.id WHERE pi.issued_at >= CAST('2026-02-01' AS DATE) AND pi.issued_at < CAST('2026-03-01' AS DATE) GROUP BY pt.name LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "medio_pago": "Efectivo",
    "total_pagado": "100.00"
  }
]
```

</details>

<details><summary>TEST-046 — EX=True, VES=0.98</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=0.98364300000000005 -->

**Pregunta**

¿Cuánto se gastó por categoría en compras informales durante febrero de 2026?

**SQL gold**

```sql
SELECT ip.expense_category, SUM(ip.amount_paid) AS total FROM informal_purchase ip WHERE ip.annulled = FALSE AND ip.date >= DATE '2026-02-01' AND ip.date < DATE '2026-03-01' GROUP BY ip.expense_category ORDER BY total DESC LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "expense_category": "CleaningSupplies",
    "total": "38.00"
  }
]
```

**SQL generada**

```sql
SELECT ip.expense_category AS expense_category, COALESCE(SUM(ip.amount_paid), 0) AS total_gasto FROM public.informal_purchase AS ip WHERE ip.date >= CAST('2026-02-01' AS DATE) AND ip.date < CAST('2026-03-01' AS DATE) AND ip.annulled = FALSE GROUP BY ip.expense_category LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "expense_category": "CleaningSupplies",
    "total_gasto": "38.00"
  }
]
```

</details>

<details><summary>TEST-047 — EX=True, VES=1.00</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=0.99934400000000001 -->

**Pregunta**

¿Cuántas órdenes de compra hubo por estado en febrero de 2026?

**SQL gold**

```sql
SELECT po.status, COUNT(*) AS total FROM purchase_order po WHERE po.issued_at >= DATE '2026-02-01' AND po.issued_at < DATE '2026-03-01' GROUP BY po.status ORDER BY total DESC LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "status": "Pending",
    "total": 1
  },
  {
    "status": "FullyReceived",
    "total": 1
  }
]
```

**SQL generada**

```sql
SELECT po.status AS status, COUNT(*) AS total FROM public.purchase_order AS po WHERE po.issued_at >= CAST('2026-02-01' AS DATE) AND po.issued_at < CAST('2026-03-01' AS DATE) GROUP BY po.status LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "status": "Pending",
    "total": "1"
  },
  {
    "status": "FullyReceived",
    "total": "1"
  }
]
```

</details>

<details><summary>TEST-048 — EX=True, VES=1.00</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=1 -->

**Pregunta**

¿Cuántas unidades recibidas hubo por producto en órdenes de compra de febrero de 2026?

**SQL gold**

```sql
SELECT p.name, SUM(poi.quantity_received) AS unidades FROM purchase_order po JOIN purchase_order_item poi ON poi.purchase_order_id = po.id JOIN product p ON p.id = poi.product_id WHERE po.issued_at >= DATE '2026-02-01' AND po.issued_at < DATE '2026-03-01' GROUP BY p.id, p.name ORDER BY unidades DESC LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "name": "Pollo entero de prueba",
    "unidades": "20.00"
  }
]
```

**SQL generada**

```sql
SELECT p.id AS id, p.name AS name, COALESCE(SUM(poi.quantity_received), 0) AS unidades_recibidas FROM public.purchase_order AS po JOIN public.purchase_order_item AS poi ON poi.purchase_order_id = po.id JOIN public.product AS p ON p.id = poi.product_id WHERE po.issued_at >= CAST('2026-02-01' AS DATE) AND po.issued_at < CAST('2026-03-01' AS DATE) GROUP BY p.id, p.name LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "id": "21",
    "name": "Pollo entero de prueba",
    "unidades_recibidas": "20.00"
  }
]
```

</details>

<details><summary>TEST-049 — EX=True, VES=0.66</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=0.657578 -->

**Pregunta**

¿Qué facturas de compra activas tienen saldo pendiente en febrero de 2026? Indica el proveedor, la serie, el número y el saldo pendiente de cada factura.

**SQL gold**

```sql
SELECT s.business_name AS proveedor, pi.series, pi.number, pi.total_amount - COALESCE(SUM(pp.amount), 0) AS saldo_pendiente FROM purchase_invoice pi JOIN supplier s ON s.id = pi.supplier_id LEFT JOIN purchase_payment pp ON pp.purchase_invoice_id = pi.id WHERE pi.active = TRUE AND pi.issued_at >= DATE '2026-02-01' AND pi.issued_at < DATE '2026-03-01' GROUP BY s.id, s.business_name, pi.id, pi.series, pi.number, pi.total_amount HAVING pi.total_amount - COALESCE(SUM(pp.amount), 0) > 0 ORDER BY saldo_pendiente DESC LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "proveedor": "Avícola Buen Sabor de Prueba",
    "series": "F026",
    "number": 990002,
    "saldo_pendiente": "136.00"
  }
]
```

**SQL generada**

```sql
SELECT s.business_name AS proveedor, pi.series AS serie, pi.number AS numero, (pi.total_amount - COALESCE(SUM(pp.amount), 0)) AS saldo_pendiente FROM public.purchase_invoice AS pi JOIN public.supplier AS s ON pi.supplier_id = s.id LEFT JOIN public.purchase_payment AS pp ON pp.purchase_invoice_id = pi.id WHERE pi.active = TRUE AND pi.issued_at >= CAST('2026-02-01' AS DATE) AND pi.issued_at < CAST('2026-03-01' AS DATE) GROUP BY s.business_name, pi.series, pi.number, pi.total_amount HAVING (pi.total_amount - COALESCE(SUM(pp.amount), 0)) > 0 LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "proveedor": "Avícola Buen Sabor de Prueba",
    "serie": "F026",
    "numero": "990002",
    "saldo_pendiente": "136.00"
  }
]
```

</details>

<details><summary>TEST-050 — EX=True, VES=0.97</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=0.973333 -->

**Pregunta**

¿Cuál fue el total de egresos de caja en febrero de 2026?

**SQL gold**

```sql
SELECT COALESCE(SUM(cm.amount), 0) AS total FROM cash_movement cm WHERE cm.type = 'EXPENSE' AND cm.created_at >= DATE '2026-02-01' AND cm.created_at < DATE '2026-03-01' LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "total": "45.00"
  }
]
```

**SQL generada**

```sql
SELECT COALESCE(SUM(cm.amount), 0) AS total_egresos FROM public.cash_movement AS cm JOIN public.cash_session AS cs ON cm.session_id = cs.id WHERE cm.type = 'EXPENSE' AND cm.created_at >= CAST('2026-02-01' AS DATE) AND cm.created_at < CAST('2026-03-01' AS DATE) LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "total_egresos": "45.00"
  }
]
```

</details>

<details><summary>TEST-051 — EX=False, VES=0.00</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=false ves=0 -->

**Pregunta**

¿Cuál fue el total de ingresos registrados en caja en febrero de 2026?

**SQL gold**

```sql
SELECT COALESCE(SUM(cm.amount), 0) AS total FROM cash_movement cm WHERE cm.type = 'INCOME' AND cm.created_at >= DATE '2026-02-01' AND cm.created_at < DATE '2026-03-01' LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "total": "120.00"
  }
]
```

**SQL generada**

```sql
SELECT COALESCE(SUM(cs.sales_cash), 0) + COALESCE(SUM(cs.sales_other), 0) AS total_ingresos FROM public.cash_session AS cs WHERE cs.closed_at >= CAST('2026-02-01' AS DATE) AND cs.closed_at < CAST('2026-03-01' AS DATE) LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "total_ingresos": "0"
  }
]
```

</details>

<details><summary>TEST-052 — EX=True, VES=1.00</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=1 -->

**Pregunta**

¿Cuántas sesiones cerradas tuvo cada caja durante febrero de 2026?

**SQL gold**

```sql
SELECT cr.name AS caja, COUNT(*) AS sesiones FROM cash_session cs JOIN cash_register cr ON cr.id = cs.cash_register_id WHERE cs.status = 'CLOSED' AND cs.closed_at >= DATE '2026-02-01' AND cs.closed_at < DATE '2026-03-01' GROUP BY cr.id, cr.name ORDER BY sesiones DESC LIMIT 50
```

**Respuesta SQL gold**

```json
[]
```

**SQL generada**

```sql
SELECT cr.name AS caja, COUNT(*) AS sesiones_cerradas FROM public.cash_session AS cs JOIN public.cash_register AS cr ON cs.cash_register_id = cr.id WHERE cs.status = 'CLOSED' AND cs.closed_at >= CAST('2026-02-01' AS DATE) AND cs.closed_at < CAST('2026-03-01' AS DATE) GROUP BY cr.name ORDER BY caja LIMIT 50
```

**Respuesta SQL generada**

```json
[]
```

</details>

<details><summary>TEST-053 — EX=True, VES=0.98</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=0.97688699999999995 -->

**Pregunta**

¿Cuánto se registró en ventas en efectivo y otros medios, desglosado por caja, en las sesiones cerradas durante febrero de 2026?

**SQL gold**

```sql
SELECT cr.name AS caja, SUM(cs.sales_cash) AS ventas_efectivo, SUM(cs.sales_other) AS ventas_otros FROM cash_session cs JOIN cash_register cr ON cr.id = cs.cash_register_id WHERE cs.status = 'CLOSED' AND cs.closed_at >= DATE '2026-02-01' AND cs.closed_at < DATE '2026-03-01' GROUP BY cr.id, cr.name ORDER BY caja LIMIT 50
```

**Respuesta SQL gold**

```json
[]
```

**SQL generada**

```sql
SELECT cr.name AS caja, COALESCE(SUM(cs.sales_cash), 0) AS total_efectivo, COALESCE(SUM(cs.sales_other), 0) AS total_otros FROM public.cash_session AS cs JOIN public.cash_register AS cr ON cs.cash_register_id = cr.id WHERE cs.status = 'CLOSED' AND cs.closed_at >= CAST('2026-02-01' AS DATE) AND cs.closed_at < CAST('2026-03-01' AS DATE) GROUP BY cr.name ORDER BY caja LIMIT 50
```

**Respuesta SQL generada**

```json
[]
```

</details>

<details><summary>TEST-054 — EX=True, VES=0.99</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=0.994865 -->

**Pregunta**

¿Cuál fue la suma de las diferencias de cierre de las sesiones cerradas en febrero de 2026?

**SQL gold**

```sql
SELECT COALESCE(SUM(cs.difference), 0) AS diferencia FROM cash_session cs WHERE cs.status = 'CLOSED' AND cs.closed_at >= DATE '2026-02-01' AND cs.closed_at < DATE '2026-03-01' LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "diferencia": "0"
  }
]
```

**SQL generada**

```sql
SELECT COALESCE(SUM(cs.difference), 0) AS suma_diferencias FROM public.cash_session AS cs WHERE cs.status = 'CLOSED' AND cs.closed_at >= CAST('2026-02-01' AS DATE) AND cs.closed_at < CAST('2026-03-01' AS DATE) LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "suma_diferencias": "0"
  }
]
```

</details>

<details><summary>TEST-055 — EX=True, VES=0.99</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=0.98767899999999997 -->

**Pregunta**

¿Cuánto dinero se movió por tipo de movimiento de caja en febrero de 2026?

**SQL gold**

```sql
SELECT cm.type, SUM(cm.amount) AS total FROM cash_movement cm WHERE cm.created_at >= DATE '2026-02-01' AND cm.created_at < DATE '2026-03-01' GROUP BY cm.type ORDER BY total DESC LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "type": "INCOME",
    "total": "120.00"
  },
  {
    "type": "EXPENSE",
    "total": "45.00"
  }
]
```

**SQL generada**

```sql
SELECT cm.type AS tipo_movimiento, COALESCE(SUM(cm.amount), 0) AS total_movido FROM public.cash_movement AS cm WHERE cm.created_at >= CAST('2026-02-01' AS DATE) AND cm.created_at < CAST('2026-03-01' AS DATE) GROUP BY cm.type LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "tipo_movimiento": "INCOME",
    "total_movido": "120.00"
  },
  {
    "tipo_movimiento": "EXPENSE",
    "total_movido": "45.00"
  }
]
```

</details>

<details><summary>TEST-056 — EX=False, VES=0.00</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=false ves=0 -->

**Pregunta**

¿Cuál fue el importe de los egresos manuales de caja, desglosado por caja registradora, en febrero de 2026?

**SQL gold**

```sql
SELECT cr.name AS caja, SUM(cm.amount) AS egresos FROM cash_movement cm JOIN cash_session cs ON cs.id = cm.session_id JOIN cash_register cr ON cr.id = cs.cash_register_id WHERE cm.type = 'EXPENSE' AND cm.created_at >= DATE '2026-02-01' AND cm.created_at < DATE '2026-03-01' GROUP BY cr.id, cr.name ORDER BY egresos DESC LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "caja": "Caja de Prueba",
    "egresos": "45.00"
  }
]
```

**SQL generada**

```sql
SELECT cr.name AS caja_registradora, COALESCE(SUM(cm.amount), 0) AS total_egresos_manual FROM public.cash_movement AS cm JOIN public.cash_session AS cs ON cm.session_id = cs.id JOIN public.cash_register AS cr ON cs.cash_register_id = cr.id WHERE cm.type = 'EXPENSE' AND cs.closed_at >= CAST('2026-02-01' AS DATE) AND cs.closed_at < CAST('2026-03-01' AS DATE) GROUP BY cr.name LIMIT 50
```

**Respuesta SQL generada**

```json
[]
```

</details>

<details><summary>TEST-057 — EX=True, VES=0.93</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=0.92975600000000003 -->

**Pregunta**

¿Cuántos movimientos y qué cantidad hubo por tipo de movimiento de inventario en febrero de 2026?

**SQL gold**

```sql
SELECT im.movement_type, COUNT(*) AS movimientos, SUM(im.quantity) AS cantidad FROM inventory_movement im WHERE im.moved_at >= DATE '2026-02-01' AND im.moved_at < DATE '2026-03-01' GROUP BY im.movement_type ORDER BY movimientos DESC LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "movement_type": "Purchase",
    "movimientos": 1,
    "cantidad": "20.00"
  },
  {
    "movement_type": "Sale",
    "movimientos": 1,
    "cantidad": "2.00"
  },
  {
    "movement_type": "Shrinkage",
    "movimientos": 1,
    "cantidad": "1.00"
  },
  {
    "movement_type": "Adjustment",
    "movimientos": 1,
    "cantidad": "3.00"
  }
]
```

**SQL generada**

```sql
SELECT im.movement_type AS tipo_movimiento, COUNT(*) AS cantidad_movimientos, COALESCE(SUM(im.quantity), 0) AS total_cantidad FROM public.inventory_movement AS im WHERE im.moved_at >= CAST('2026-02-01' AS DATE) AND im.moved_at < CAST('2026-03-01' AS DATE) GROUP BY im.movement_type LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "tipo_movimiento": "Purchase",
    "cantidad_movimientos": "1",
    "total_cantidad": "20.00"
  },
  {
    "tipo_movimiento": "Sale",
    "cantidad_movimientos": "1",
    "total_cantidad": "2.00"
  },
  {
    "tipo_movimiento": "Shrinkage",
    "cantidad_movimientos": "1",
    "total_cantidad": "1.00"
  },
  {
    "tipo_movimiento": "Adjustment",
    "cantidad_movimientos": "1",
    "total_cantidad": "3.00"
  }
]
```

</details>

<details><summary>TEST-058 — EX=True, VES=1.00</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=1 -->

**Pregunta**

¿Qué productos tuvieron salidas por venta y cuántas unidades en febrero de 2026?

**SQL gold**

```sql
SELECT p.name, SUM(im.quantity) AS cantidad FROM inventory_movement im JOIN product p ON p.id = im.product_id WHERE im.movement_type = 'Sale' AND im.moved_at >= DATE '2026-02-01' AND im.moved_at < DATE '2026-03-01' GROUP BY p.id, p.name ORDER BY cantidad DESC LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "name": "Pollo a la brasa de prueba",
    "cantidad": "2.00"
  }
]
```

**SQL generada**

```sql
SELECT p.name AS producto, COALESCE(SUM(im.quantity), 0) AS unidades_vendidas FROM public.inventory_movement AS im JOIN public.product AS p ON im.product_id = p.id WHERE im.movement_type = 'Sale' AND im.moved_at >= CAST('2026-02-01 00:00:00' AS TIMESTAMP) AND im.moved_at < CAST('2026-03-01 00:00:00' AS TIMESTAMP) GROUP BY p.name ORDER BY unidades_vendidas DESC LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "producto": "Pollo a la brasa de prueba",
    "unidades_vendidas": "2.00"
  }
]
```

</details>

<details><summary>TEST-059 — EX=True, VES=1.00</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=1 -->

**Pregunta**

¿Qué productos tuvieron mermas y qué cantidad en febrero de 2026?

**SQL gold**

```sql
SELECT p.name, SUM(im.quantity) AS cantidad FROM inventory_movement im JOIN product p ON p.id = im.product_id WHERE im.movement_type = 'Shrinkage' AND im.moved_at >= DATE '2026-02-01' AND im.moved_at < DATE '2026-03-01' GROUP BY p.id, p.name ORDER BY cantidad DESC LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "name": "Pollo entero de prueba",
    "cantidad": "1.00"
  }
]
```

**SQL generada**

```sql
SELECT p.name AS name, SUM(im.quantity) AS total_shrinkage FROM public.inventory_movement AS im JOIN public.product AS p ON im.product_id = p.id WHERE im.movement_type = 'Shrinkage' AND im.moved_at >= CAST('2026-02-01' AS DATE) AND im.moved_at < CAST('2026-03-01' AS DATE) GROUP BY p.name LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "name": "Pollo entero de prueba",
    "total_shrinkage": "1.00"
  }
]
```

</details>

<details><summary>TEST-060 — EX=True, VES=0.97</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=0.97014699999999998 -->

**Pregunta**

¿Qué insumos ingresaron por compras y en qué cantidad durante febrero de 2026?

**SQL gold**

```sql
SELECT p.name, SUM(im.quantity) AS cantidad FROM inventory_movement im JOIN product p ON p.id = im.product_id WHERE im.movement_type = 'Purchase' AND im.moved_at >= DATE '2026-02-01' AND im.moved_at < DATE '2026-03-01' GROUP BY p.id, p.name ORDER BY cantidad DESC LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "name": "Pollo entero de prueba",
    "cantidad": "20.00"
  }
]
```

**SQL generada**

```sql
SELECT p.name AS insumo, COALESCE(SUM(im.quantity), 0) AS cantidad FROM public.inventory_movement AS im JOIN public.product AS p ON im.product_id = p.id WHERE im.movement_type = 'Purchase' AND im.moved_at >= CAST('2026-02-01' AS DATE) AND im.moved_at < CAST('2026-03-01' AS DATE) GROUP BY p.name LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "insumo": "Pollo entero de prueba",
    "cantidad": "20.00"
  }
]
```

</details>

<details><summary>TEST-061 — EX=True, VES=0.97</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=0.97392599999999996 -->

**Pregunta**

¿Cuántas transformaciones no anuladas hubo en febrero de 2026?

**SQL gold**

```sql
SELECT COUNT(*) AS total FROM transformation t WHERE t.annulled = FALSE AND t.date >= DATE '2026-02-01' AND t.date < DATE '2026-03-01' LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "total": 1
  }
]
```

**SQL generada**

```sql
SELECT COUNT(*) AS total_transformaciones FROM public.transformation AS t WHERE t.annulled = FALSE AND t.date >= CAST('2026-02-01' AS DATE) AND t.date < CAST('2026-03-01' AS DATE) LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "total_transformaciones": "1"
  }
]
```

</details>

<details><summary>TEST-062 — EX=True, VES=1.00</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=1 -->

**Pregunta**

¿Qué cantidades de tipo Consumo y Producido hubo en transformaciones no anuladas durante febrero de 2026?

**SQL gold**

```sql
SELECT ti.item_type, SUM(ti.quantity) AS cantidad FROM transformation t JOIN transformation_item ti ON ti.transformation_id = t.id WHERE t.annulled = FALSE AND t.date >= DATE '2026-02-01' AND t.date < DATE '2026-03-01' GROUP BY ti.item_type ORDER BY ti.item_type LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "item_type": "Consumo",
    "cantidad": "5.00"
  },
  {
    "item_type": "Producido",
    "cantidad": "2.00"
  }
]
```

**SQL generada**

```sql
SELECT ti.item_type AS tipo, SUM(ti.quantity) AS total_cantidad FROM public.transformation_item AS ti JOIN public.transformation AS t ON ti.transformation_id = t.id WHERE t.annulled = FALSE AND t.date >= CAST('2026-02-01' AS DATE) AND t.date < CAST('2026-03-01' AS DATE) GROUP BY ti.item_type LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "tipo": "Consumo",
    "total_cantidad": "5.00"
  },
  {
    "tipo": "Producido",
    "total_cantidad": "2.00"
  }
]
```

</details>

<details><summary>TEST-063 — EX=True, VES=1.00</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=0.99731300000000001 -->

**Pregunta**

¿Qué productos tuvieron ajustes de inventario y en qué cantidad en febrero de 2026?

**SQL gold**

```sql
SELECT p.name, SUM(im.quantity) AS cantidad FROM inventory_movement im JOIN product p ON p.id = im.product_id WHERE im.movement_type = 'Adjustment' AND im.moved_at >= DATE '2026-02-01' AND im.moved_at < DATE '2026-03-01' GROUP BY p.id, p.name ORDER BY cantidad DESC LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "name": "Pollo entero de prueba",
    "cantidad": "3.00"
  }
]
```

**SQL generada**

```sql
SELECT p.name AS producto, SUM(im.quantity) AS cantidad_ajustada FROM public.inventory_movement AS im JOIN public.product AS p ON im.product_id = p.id WHERE im.movement_type = 'Adjustment' AND im.moved_at >= CAST('2026-02-01' AS DATE) AND im.moved_at < CAST('2026-03-01' AS DATE) GROUP BY p.name LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "producto": "Pollo entero de prueba",
    "cantidad_ajustada": "3.00"
  }
]
```

</details>

<details><summary>TEST-064 — EX=True, VES=0.97</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=0.97332399999999997 -->

**Pregunta**

¿Cuánto sumaron el debe y el haber de los asientos registrados en febrero de 2026?

**SQL gold**

```sql
SELECT COALESCE(SUM(jed.debit), 0) AS total_debe, COALESCE(SUM(jed.credit), 0) AS total_haber FROM journal_entry je JOIN journal_entry_detail jed ON jed.entry_id = je.id WHERE je.status = TRUE AND je.entry_date >= DATE '2026-02-01' AND je.entry_date < DATE '2026-03-01' LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "total_debe": "0",
    "total_haber": "0"
  }
]
```

**SQL generada**

```sql
SELECT COALESCE(SUM(jed.debit), 0) AS total_debit, COALESCE(SUM(jed.credit), 0) AS total_credit FROM public.journal_entry AS je JOIN public.journal_entry_detail AS jed ON jed.entry_id = je.id WHERE (je.entry_date >= CAST('2026-02-01' AS DATE) AND je.entry_date < CAST('2026-03-01' AS DATE)) AND je.status = TRUE LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "total_debit": "0",
    "total_credit": "0"
  }
]
```

</details>

<details><summary>TEST-065 — EX=True, VES=1.00</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=1 -->

**Pregunta**

¿Cuál fue el saldo neto por cuenta contable en febrero de 2026?

**SQL gold**

```sql
SELECT aa.code, aa.name, SUM(jed.debit) - SUM(jed.credit) AS saldo FROM journal_entry je JOIN journal_entry_detail jed ON jed.entry_id = je.id JOIN accounting_account aa ON aa.id = jed.account_id WHERE je.status = TRUE AND je.entry_date >= DATE '2026-02-01' AND je.entry_date < DATE '2026-03-01' GROUP BY aa.id, aa.code, aa.name ORDER BY aa.code LIMIT 50
```

**Respuesta SQL gold**

```json
[]
```

**SQL generada**

```sql
SELECT aa.code AS cuenta_codigo, aa.name AS cuenta_nombre, COALESCE(SUM(jed.debit), 0) - COALESCE(SUM(jed.credit), 0) AS saldo_neto FROM public.journal_entry AS je JOIN public.journal_entry_detail AS jed ON jed.entry_id = je.id JOIN public.accounting_account AS aa ON jed.account_id = aa.id WHERE (je.entry_date >= CAST('2026-02-01' AS DATE) AND je.entry_date < CAST('2026-03-01' AS DATE)) AND je.status = TRUE GROUP BY aa.code, aa.name LIMIT 50
```

**Respuesta SQL generada**

```json
[]
```

</details>

<details><summary>TEST-066 — EX=True, VES=0.98</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=0.97971600000000003 -->

**Pregunta**

¿Cuántos asientos registrados hubo por diario en febrero de 2026?

**SQL gold**

```sql
SELECT je.book, COUNT(*) AS total FROM journal_entry je WHERE je.status = TRUE AND je.entry_date >= DATE '2026-02-01' AND je.entry_date < DATE '2026-03-01' GROUP BY je.book ORDER BY total DESC LIMIT 50
```

**Respuesta SQL gold**

```json
[]
```

**SQL generada**

```sql
SELECT je.book AS diario, COUNT(*) AS total_asientos FROM public.journal_entry AS je WHERE (je.entry_date >= CAST('2026-02-01' AS DATE) AND je.entry_date < CAST('2026-03-01' AS DATE)) AND je.status = TRUE GROUP BY je.book LIMIT 50
```

**Respuesta SQL generada**

```json
[]
```

</details>

<details><summary>TEST-067 — EX=True, VES=1.00</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=1 -->

**Pregunta**

¿Qué asientos registrados no cuadraron entre debe y haber en febrero de 2026? Indica el código, la fecha, el total al debe y el total al haber de cada asiento.

**SQL gold**

```sql
SELECT je.code, je.entry_date, SUM(jed.debit) AS total_debe, SUM(jed.credit) AS total_haber FROM journal_entry je JOIN journal_entry_detail jed ON jed.entry_id = je.id WHERE je.status = TRUE AND je.entry_date >= DATE '2026-02-01' AND je.entry_date < DATE '2026-03-01' GROUP BY je.id, je.code, je.entry_date HAVING ABS(SUM(jed.debit) - SUM(jed.credit)) > 0.01 ORDER BY je.entry_date DESC LIMIT 50
```

**Respuesta SQL gold**

```json
[]
```

**SQL generada**

```sql
SELECT je.code AS code, je.entry_date AS entry_date, SUM(jed.debit) AS total_debe, SUM(jed.credit) AS total_haber FROM public.journal_entry AS je JOIN public.journal_entry_detail AS jed ON jed.entry_id = je.id WHERE (je.entry_date >= CAST('2026-02-01' AS DATE) AND je.entry_date < CAST('2026-03-01' AS DATE)) AND je.status = TRUE GROUP BY je.id, je.code, je.entry_date HAVING ABS(SUM(jed.debit) - SUM(jed.credit)) > 0.01 LIMIT 50
```

**Respuesta SQL generada**

```json
[]
```

</details>

<details><summary>TEST-068 — EX=True, VES=0.99</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=0.99458599999999997 -->

**Pregunta**

¿Cuál fue el saldo neto del elemento contable 2 en febrero de 2026?

**SQL gold**

```sql
SELECT COALESCE(SUM(jed.debit), 0) - COALESCE(SUM(jed.credit), 0) AS saldo FROM journal_entry je JOIN journal_entry_detail jed ON jed.entry_id = je.id JOIN accounting_account aa ON aa.id = jed.account_id WHERE je.status = TRUE AND aa.code LIKE '2%' AND je.entry_date >= DATE '2026-02-01' AND je.entry_date < DATE '2026-03-01' LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "saldo": "0"
  }
]
```

**SQL generada**

```sql
SELECT COALESCE(SUM(jed.debit), 0) - COALESCE(SUM(jed.credit), 0) AS saldo FROM public.journal_entry_detail AS jed JOIN public.journal_entry AS je ON jed.entry_id = je.id JOIN public.accounting_account AS aa ON jed.account_id = aa.id WHERE (aa.code = '2' AND je.entry_date >= CAST('2026-02-01' AS DATE) AND je.entry_date < CAST('2026-03-01' AS DATE)) AND je.status = TRUE LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "saldo": "0"
  }
]
```

</details>

<details><summary>TEST-069 — EX=True, VES=1.00</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=1 -->

**Pregunta**

¿Cuánto sumaron el debe y el haber por tipo de cuenta en febrero de 2026?

**SQL gold**

```sql
SELECT aa.type, SUM(jed.debit) AS total_debe, SUM(jed.credit) AS total_haber FROM journal_entry je JOIN journal_entry_detail jed ON jed.entry_id = je.id JOIN accounting_account aa ON aa.id = jed.account_id WHERE je.status = TRUE AND je.entry_date >= DATE '2026-02-01' AND je.entry_date < DATE '2026-03-01' GROUP BY aa.type ORDER BY aa.type LIMIT 50
```

**Respuesta SQL gold**

```json
[]
```

**SQL generada**

```sql
SELECT aa.type AS tipo, COALESCE(SUM(jed.debit), 0) AS total_debe, COALESCE(SUM(jed.credit), 0) AS total_haber FROM public.journal_entry_detail AS jed JOIN public.journal_entry AS je ON jed.entry_id = je.id JOIN public.accounting_account AS aa ON jed.account_id = aa.id WHERE (je.entry_date >= CAST('2026-02-01' AS DATE) AND je.entry_date < CAST('2026-03-01' AS DATE)) AND je.status = TRUE GROUP BY aa.type LIMIT 50
```

**Respuesta SQL generada**

```json
[]
```

</details>

<details><summary>TEST-070 — EX=True, VES=0.98</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=0.98314800000000002 -->

**Pregunta**

¿Cuántos periodos contables con estado abierto estuvieron vigentes en algún momento de febrero de 2026?

**SQL gold**

```sql
SELECT COUNT(*) AS total FROM accounting_period ap WHERE ap.status = 'OPEN' AND ap.start_date < DATE '2026-03-01' AND ap.end_date >= DATE '2026-02-01' LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "total": 1
  }
]
```

**SQL generada**

```sql
SELECT COUNT(*) AS periodos_abiertos FROM public.accounting_period AS ap WHERE ap.status = 'OPEN' AND ap.start_date < CAST('2026-03-01' AS DATE) AND ap.end_date >= CAST('2026-02-01' AS DATE) LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "periodos_abiertos": "1"
  }
]
```

</details>

<details><summary>TEST-071 — EX=True, VES=1.00</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=0.99801099999999998 -->

**Pregunta**

¿Cuál fue el importe total de los comprobantes emitidos en marzo de 2026?

**SQL gold**

```sql
SELECT COALESCE(SUM(si.total_amount), 0) AS total FROM sales_invoice si WHERE si.status = 'Issued' AND si.issued_at >= DATE '2026-03-01' AND si.issued_at < DATE '2026-04-01' LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "total": "165.00"
  }
]
```

**SQL generada**

```sql
SELECT COALESCE(SUM(si.total_amount), 0) AS total_importe FROM public.sales_invoice AS si WHERE si.issued_at >= CAST('2026-03-01' AS DATE) AND si.issued_at < CAST('2026-04-01' AS DATE) LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "total_importe": "165.00"
  }
]
```

</details>

<details><summary>TEST-072 — EX=True, VES=1.00</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=1 -->

**Pregunta**

¿Cuánto se facturó por cada tipo de comprobante en marzo de 2026?

**SQL gold**

```sql
SELECT si.voucher_type, SUM(si.total_amount) AS total FROM sales_invoice si WHERE si.status = 'Issued' AND si.issued_at >= DATE '2026-03-01' AND si.issued_at < DATE '2026-04-01' GROUP BY si.voucher_type ORDER BY total DESC LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "voucher_type": "Boleta",
    "total": "110.00"
  },
  {
    "voucher_type": "Factura",
    "total": "55.00"
  }
]
```

**SQL generada**

```sql
SELECT si.voucher_type AS tipo_comprobante, SUM(si.total_amount) AS total_facturado FROM public.sales_invoice AS si WHERE si.issued_at >= CAST('2026-03-01' AS DATE) AND si.issued_at < CAST('2026-04-01' AS DATE) GROUP BY si.voucher_type LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "tipo_comprobante": "Boleta",
    "total_facturado": "110.00"
  },
  {
    "tipo_comprobante": "Factura",
    "total_facturado": "55.00"
  }
]
```

</details>

<details><summary>TEST-073 — EX=True, VES=0.99</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=0.98835099999999998 -->

**Pregunta**

¿Cuánto se cobró por cada medio de pago en marzo de 2026?

**SQL gold**

```sql
SELECT pt.name AS medio, SUM(sp.amount) AS total FROM sales_payment sp JOIN payment_type pt ON pt.id = sp.payment_type_id WHERE sp.paid_at >= DATE '2026-03-01' AND sp.paid_at < DATE '2026-04-01' GROUP BY pt.id, pt.name ORDER BY total DESC LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "medio": "Tarjeta",
    "total": "95.00"
  },
  {
    "medio": "Efectivo",
    "total": "70.00"
  }
]
```

**SQL generada**

```sql
SELECT pt.name AS medio_pago, COALESCE(SUM(sp.amount), 0) AS total_cobrado FROM public.sales_payment AS sp JOIN public.payment_type AS pt ON sp.payment_type_id = pt.id WHERE sp.paid_at >= CAST('2026-03-01' AS DATE) AND sp.paid_at < CAST('2026-04-01' AS DATE) GROUP BY pt.name ORDER BY total_cobrado DESC LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "medio_pago": "Tarjeta",
    "total_cobrado": "95.00"
  },
  {
    "medio_pago": "Efectivo",
    "total_cobrado": "70.00"
  }
]
```

</details>

<details><summary>TEST-074 — EX=True, VES=1.00</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=1 -->

**Pregunta**

¿Cuántos pedidos cerrados para llevar hubo en marzo de 2026?

**SQL gold**

```sql
SELECT COUNT(*) AS total FROM sales_order so WHERE so.order_type = 'Llevar' AND so.status = 'Closed' AND so.ordered_at >= DATE '2026-03-01' AND so.ordered_at < DATE '2026-04-01' LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "total": 1
  }
]
```

**SQL generada**

```sql
SELECT COUNT(*) AS total_pedidos_cerrados_para_llevar FROM public.sales_order AS so WHERE so.order_type = 'Llevar' AND so.status = 'Closed' AND so.ordered_at >= CAST('2026-03-01 00:00:00' AS TIMESTAMP) AND so.ordered_at < CAST('2026-04-01 00:00:00' AS TIMESTAMP) LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "total_pedidos_cerrados_para_llevar": "1"
  }
]
```

</details>

<details><summary>TEST-075 — EX=True, VES=1.00</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=1 -->

**Pregunta**

¿Qué productos vendieron más unidades en pedidos cerrados durante marzo de 2026?

**SQL gold**

```sql
SELECT p.name, SUM(oi.quantity) AS unidades FROM sales_order so JOIN order_item oi ON oi.order_id = so.id JOIN product p ON p.id = oi.product_id WHERE so.status = 'Closed' AND p.sellable = TRUE AND so.ordered_at >= DATE '2026-03-01' AND so.ordered_at < DATE '2026-04-01' GROUP BY p.id, p.name ORDER BY unidades DESC LIMIT 5
```

**Respuesta SQL gold**

```json
[
  {
    "name": "Pollo a la brasa de prueba",
    "unidades": 3
  }
]
```

**SQL generada**

```sql
SELECT p.name AS producto, SUM(oi.quantity) AS unidades_vendidas FROM public.sales_order AS so JOIN public.order_item AS oi ON oi.order_id = so.id JOIN public.product AS p ON p.id = oi.product_id WHERE so.status = 'Closed' AND so.ordered_at >= CAST('2026-03-01' AS DATE) AND so.ordered_at < CAST('2026-04-01' AS DATE) GROUP BY p.name ORDER BY unidades_vendidas DESC LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "producto": "Pollo a la brasa de prueba",
    "unidades_vendidas": "3"
  }
]
```

</details>

<details><summary>TEST-076 — EX=True, VES=0.99</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=0.99060899999999996 -->

**Pregunta**

¿Cuál fue el total vendido por canal de pedido en marzo de 2026?

**SQL gold**

```sql
SELECT so.order_type, SUM(oi.subtotal) AS total FROM sales_order so JOIN order_item oi ON oi.order_id = so.id WHERE so.status = 'Closed' AND so.ordered_at >= DATE '2026-03-01' AND so.ordered_at < DATE '2026-04-01' GROUP BY so.order_type ORDER BY total DESC LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "order_type": "Mesa",
    "total": "110.00"
  },
  {
    "order_type": "Llevar",
    "total": "55.00"
  }
]
```

**SQL generada**

```sql
SELECT so.order_type AS canal, COALESCE(SUM(si.total_amount), 0) AS total_vendido FROM public.sales_invoice AS si JOIN public.sales_order AS so ON si.order_id = so.id WHERE si.issued_at >= CAST('2026-03-01' AS DATE) AND si.issued_at < CAST('2026-04-01' AS DATE) GROUP BY so.order_type LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "canal": "Llevar",
    "total_vendido": "55.00"
  },
  {
    "canal": "Mesa",
    "total_vendido": "110.00"
  }
]
```

</details>

<details><summary>TEST-077 — EX=True, VES=1.00</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=0.99739100000000003 -->

**Pregunta**

¿Cuántos pedidos cerrados se atendieron en cada mesa durante marzo de 2026?

**SQL gold**

```sql
SELECT dt.number AS mesa, COUNT(DISTINCT so.id) AS pedidos FROM sales_order so JOIN order_table ot ON ot.order_id = so.id JOIN dining_table dt ON dt.id = ot.table_id WHERE so.status = 'Closed' AND so.order_type = 'Mesa' AND so.ordered_at >= DATE '2026-03-01' AND so.ordered_at < DATE '2026-04-01' GROUP BY dt.id, dt.number ORDER BY dt.number LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "mesa": 99,
    "pedidos": 1
  }
]
```

**SQL generada**

```sql
SELECT dt.number AS mesa, COUNT(*) AS pedidos_cerrados FROM public.sales_order AS so JOIN public.order_table AS ot ON ot.order_id = so.id JOIN public.dining_table AS dt ON dt.id = ot.table_id WHERE so.status = 'Closed' AND so.ordered_at >= CAST('2026-03-01' AS DATE) AND so.ordered_at < CAST('2026-04-01' AS DATE) GROUP BY dt.number ORDER BY mesa LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "mesa": "99",
    "pedidos_cerrados": "1"
  }
]
```

</details>

<details><summary>TEST-078 — EX=False, VES=0.00</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=false ves=0 -->

**Pregunta**

¿Cuál fue el total de facturas de compra activas en marzo de 2026?

**SQL gold**

```sql
SELECT COALESCE(SUM(pi.total_amount), 0) AS total FROM purchase_invoice pi WHERE pi.active = TRUE AND pi.issued_at >= DATE '2026-03-01' AND pi.issued_at < DATE '2026-04-01' LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "total": "236.00"
  }
]
```

**SQL generada**

```sql
SELECT COUNT(*) AS total_facturas FROM public.purchase_invoice AS pi WHERE pi.active = TRUE AND pi.issued_at >= CAST('2026-03-01' AS DATE) AND pi.issued_at < CAST('2026-04-01' AS DATE) LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "total_facturas": "1"
  }
]
```

</details>

<details><summary>TEST-079 — EX=True, VES=0.98</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=0.97912299999999997 -->

**Pregunta**

¿Cuánto se compró a cada proveedor en marzo de 2026?

**SQL gold**

```sql
SELECT s.business_name AS proveedor, SUM(pi.total_amount) AS total FROM purchase_invoice pi JOIN supplier s ON s.id = pi.supplier_id WHERE pi.active = TRUE AND pi.issued_at >= DATE '2026-03-01' AND pi.issued_at < DATE '2026-04-01' GROUP BY s.id, s.business_name ORDER BY total DESC LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "proveedor": "Avícola Buen Sabor de Prueba",
    "total": "236.00"
  }
]
```

**SQL generada**

```sql
SELECT s.business_name AS proveedor, COALESCE(SUM(pi.total_amount), 0) AS total_comprado FROM public.purchase_invoice AS pi JOIN public.supplier AS s ON pi.supplier_id = s.id WHERE pi.issued_at >= CAST('2026-03-01' AS DATE) AND pi.issued_at < CAST('2026-04-01' AS DATE) GROUP BY s.business_name ORDER BY total_comprado DESC LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "proveedor": "Avícola Buen Sabor de Prueba",
    "total_comprado": "236.00"
  }
]
```

</details>

<details><summary>TEST-080 — EX=True, VES=0.99</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=0.98813099999999998 -->

**Pregunta**

¿Cuánto se pagó por cada medio de pago a proveedores en marzo de 2026?

**SQL gold**

```sql
SELECT pt.name AS medio, SUM(pp.amount) AS total FROM purchase_payment pp JOIN payment_type pt ON pt.id = pp.payment_type_id WHERE pp.paid_at >= DATE '2026-03-01' AND pp.paid_at < DATE '2026-04-01' GROUP BY pt.id, pt.name ORDER BY total DESC LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "medio": "Efectivo",
    "total": "100.00"
  }
]
```

**SQL generada**

```sql
SELECT pt.name AS medio_pago, COALESCE(SUM(pp.amount), 0) AS total_pagado FROM public.purchase_payment AS pp JOIN public.purchase_invoice AS pi ON pp.purchase_invoice_id = pi.id JOIN public.payment_type AS pt ON pp.payment_type_id = pt.id WHERE pi.issued_at >= CAST('2026-03-01' AS DATE) AND pi.issued_at < CAST('2026-04-01' AS DATE) GROUP BY pt.name LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "medio_pago": "Efectivo",
    "total_pagado": "100.00"
  }
]
```

</details>

<details><summary>TEST-081 — EX=True, VES=0.89</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=0.89094799999999996 -->

**Pregunta**

¿Cuánto se gastó por categoría en compras informales durante marzo de 2026?

**SQL gold**

```sql
SELECT ip.expense_category, SUM(ip.amount_paid) AS total FROM informal_purchase ip WHERE ip.annulled = FALSE AND ip.date >= DATE '2026-03-01' AND ip.date < DATE '2026-04-01' GROUP BY ip.expense_category ORDER BY total DESC LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "expense_category": "CleaningSupplies",
    "total": "38.00"
  }
]
```

**SQL generada**

```sql
SELECT ip.expense_category AS expense_category, COALESCE(SUM(ip.amount_paid), 0) AS total_gastado FROM public.informal_purchase AS ip WHERE ip.annulled = FALSE AND ip.date >= CAST('2026-03-01' AS DATE) AND ip.date < CAST('2026-04-01' AS DATE) GROUP BY ip.expense_category LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "expense_category": "CleaningSupplies",
    "total_gastado": "38.00"
  }
]
```

</details>

<details><summary>TEST-082 — EX=True, VES=1.00</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=1 -->

**Pregunta**

¿Cuántas órdenes de compra hubo por estado en marzo de 2026?

**SQL gold**

```sql
SELECT po.status, COUNT(*) AS total FROM purchase_order po WHERE po.issued_at >= DATE '2026-03-01' AND po.issued_at < DATE '2026-04-01' GROUP BY po.status ORDER BY total DESC LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "status": "Pending",
    "total": 1
  },
  {
    "status": "FullyReceived",
    "total": 1
  }
]
```

**SQL generada**

```sql
SELECT po.status AS estado, COUNT(*) AS total_ordenes FROM public.purchase_order AS po WHERE po.issued_at >= CAST('2026-03-01' AS DATE) AND po.issued_at < CAST('2026-04-01' AS DATE) GROUP BY po.status LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "estado": "Pending",
    "total_ordenes": "1"
  },
  {
    "estado": "FullyReceived",
    "total_ordenes": "1"
  }
]
```

</details>

<details><summary>TEST-083 — EX=True, VES=1.00</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=1 -->

**Pregunta**

¿Cuántas unidades recibidas hubo por producto en órdenes de compra de marzo de 2026?

**SQL gold**

```sql
SELECT p.name, SUM(poi.quantity_received) AS unidades FROM purchase_order po JOIN purchase_order_item poi ON poi.purchase_order_id = po.id JOIN product p ON p.id = poi.product_id WHERE po.issued_at >= DATE '2026-03-01' AND po.issued_at < DATE '2026-04-01' GROUP BY p.id, p.name ORDER BY unidades DESC LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "name": "Pollo entero de prueba",
    "unidades": "20.00"
  }
]
```

**SQL generada**

```sql
SELECT p.name AS producto, COALESCE(SUM(poi.quantity_received), 0) AS unidades_recibidas FROM public.purchase_order AS po JOIN public.purchase_order_item AS poi ON poi.purchase_order_id = po.id JOIN public.product AS p ON p.id = poi.product_id WHERE po.issued_at >= CAST('2026-03-01' AS DATE) AND po.issued_at < CAST('2026-04-01' AS DATE) GROUP BY p.name LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "producto": "Pollo entero de prueba",
    "unidades_recibidas": "20.00"
  }
]
```

</details>

<details><summary>TEST-084 — EX=False, VES=0.00</summary>

<!-- sql-agent-case exact=false succeeded=false accuracy=false ves=0 -->

**Pregunta**

¿Qué facturas de compra activas tienen saldo pendiente en marzo de 2026? Indica el proveedor, la serie, el número y el saldo pendiente de cada factura.

**SQL gold**

```sql
SELECT s.business_name AS proveedor, pi.series, pi.number, pi.total_amount - COALESCE(SUM(pp.amount), 0) AS saldo_pendiente FROM purchase_invoice pi JOIN supplier s ON s.id = pi.supplier_id LEFT JOIN purchase_payment pp ON pp.purchase_invoice_id = pi.id WHERE pi.active = TRUE AND pi.issued_at >= DATE '2026-03-01' AND pi.issued_at < DATE '2026-04-01' GROUP BY s.id, s.business_name, pi.id, pi.series, pi.number, pi.total_amount HAVING pi.total_amount - COALESCE(SUM(pp.amount), 0) > 0 ORDER BY saldo_pendiente DESC LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "proveedor": "Avícola Buen Sabor de Prueba",
    "series": "F026",
    "number": 990003,
    "saldo_pendiente": "136.00"
  }
]
```

**SQL generada**

```sql
[SIN SQL]
```

**Respuesta SQL generada**

```json
[NO EJECUTADA]
```

</details>

<details><summary>TEST-085 — EX=True, VES=0.98</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=0.97647200000000001 -->

**Pregunta**

¿Cuál fue el total de egresos de caja en marzo de 2026?

**SQL gold**

```sql
SELECT COALESCE(SUM(cm.amount), 0) AS total FROM cash_movement cm WHERE cm.type = 'EXPENSE' AND cm.created_at >= DATE '2026-03-01' AND cm.created_at < DATE '2026-04-01' LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "total": "45.00"
  }
]
```

**SQL generada**

```sql
SELECT COALESCE(SUM(cm.amount), 0) AS total_egresos FROM public.cash_movement AS cm JOIN public.cash_session AS cs ON cm.session_id = cs.id WHERE cm.type = 'EXPENSE' AND cm.created_at >= CAST('2026-03-01' AS DATE) AND cm.created_at < CAST('2026-04-01' AS DATE) LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "total_egresos": "45.00"
  }
]
```

</details>

<details><summary>TEST-086 — EX=False, VES=0.00</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=false ves=0 -->

**Pregunta**

¿Cuál fue el total de ingresos registrados en caja en marzo de 2026?

**SQL gold**

```sql
SELECT COALESCE(SUM(cm.amount), 0) AS total FROM cash_movement cm WHERE cm.type = 'INCOME' AND cm.created_at >= DATE '2026-03-01' AND cm.created_at < DATE '2026-04-01' LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "total": "120.00"
  }
]
```

**SQL generada**

```sql
SELECT COALESCE(SUM(cs.sales_cash), 0) AS total_ingresos_caja FROM public.cash_session AS cs WHERE cs.status = 'CLOSED' AND cs.closed_at >= CAST('2026-03-01' AS DATE) AND cs.closed_at < CAST('2026-04-01' AS DATE) LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "total_ingresos_caja": "1700.00"
  }
]
```

</details>

<details><summary>TEST-087 — EX=True, VES=1.00</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=1 -->

**Pregunta**

¿Cuántas sesiones cerradas tuvo cada caja durante marzo de 2026?

**SQL gold**

```sql
SELECT cr.name AS caja, COUNT(*) AS sesiones FROM cash_session cs JOIN cash_register cr ON cr.id = cs.cash_register_id WHERE cs.status = 'CLOSED' AND cs.closed_at >= DATE '2026-03-01' AND cs.closed_at < DATE '2026-04-01' GROUP BY cr.id, cr.name ORDER BY sesiones DESC LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "caja": "Caja de Prueba",
    "sesiones": 2
  }
]
```

**SQL generada**

```sql
SELECT cr.name AS caja, COUNT(*) AS sesiones_cerradas FROM public.cash_register AS cr JOIN public.cash_session AS cs ON cs.cash_register_id = cr.id WHERE cs.status = 'CLOSED' AND cs.closed_at >= CAST('2026-03-01' AS DATE) AND cs.closed_at < CAST('2026-04-01' AS DATE) GROUP BY cr.name LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "caja": "Caja de Prueba",
    "sesiones_cerradas": "2"
  }
]
```

</details>

<details><summary>TEST-088 — EX=True, VES=0.98</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=0.97604400000000002 -->

**Pregunta**

¿Cuánto se registró en ventas en efectivo y otros medios, desglosado por caja, en las sesiones cerradas durante marzo de 2026?

**SQL gold**

```sql
SELECT cr.name AS caja, SUM(cs.sales_cash) AS ventas_efectivo, SUM(cs.sales_other) AS ventas_otros FROM cash_session cs JOIN cash_register cr ON cr.id = cs.cash_register_id WHERE cs.status = 'CLOSED' AND cs.closed_at >= DATE '2026-03-01' AND cs.closed_at < DATE '2026-04-01' GROUP BY cr.id, cr.name ORDER BY caja LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "caja": "Caja de Prueba",
    "ventas_efectivo": "1700.00",
    "ventas_otros": "840.00"
  }
]
```

**SQL generada**

```sql
SELECT cr.name AS caja, COALESCE(SUM(cs.sales_cash), 0) AS total_efectivo, COALESCE(SUM(cs.sales_other), 0) AS total_otros FROM public.cash_session AS cs JOIN public.cash_register AS cr ON cs.cash_register_id = cr.id WHERE cs.status = 'CLOSED' AND cs.closed_at >= CAST('2026-03-01' AS DATE) AND cs.closed_at < CAST('2026-04-01' AS DATE) GROUP BY cr.name ORDER BY caja LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "caja": "Caja de Prueba",
    "total_efectivo": "1700.00",
    "total_otros": "840.00"
  }
]
```

</details>

<details><summary>TEST-089 — EX=True, VES=0.49</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=0.49258999999999997 -->

**Pregunta**

¿Cuál fue la suma de las diferencias de cierre de las sesiones cerradas en marzo de 2026?

**SQL gold**

```sql
SELECT COALESCE(SUM(cs.difference), 0) AS diferencia FROM cash_session cs WHERE cs.status = 'CLOSED' AND cs.closed_at >= DATE '2026-03-01' AND cs.closed_at < DATE '2026-04-01' LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "diferencia": "-10.00"
  }
]
```

**SQL generada**

```sql
SELECT COALESCE(SUM(cs.difference), 0) AS suma_diferencias FROM public.cash_session AS cs WHERE cs.status = 'CLOSED' AND cs.closed_at >= CAST('2026-03-01' AS DATE) AND cs.closed_at < CAST('2026-04-01' AS DATE) LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "suma_diferencias": "-10.00"
  }
]
```

</details>

<details><summary>TEST-090 — EX=True, VES=0.97</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=0.96709199999999995 -->

**Pregunta**

¿Cuánto dinero se movió por tipo de movimiento de caja en marzo de 2026?

**SQL gold**

```sql
SELECT cm.type, SUM(cm.amount) AS total FROM cash_movement cm WHERE cm.created_at >= DATE '2026-03-01' AND cm.created_at < DATE '2026-04-01' GROUP BY cm.type ORDER BY total DESC LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "type": "INCOME",
    "total": "120.00"
  },
  {
    "type": "EXPENSE",
    "total": "45.00"
  }
]
```

**SQL generada**

```sql
SELECT cm.type AS tipo_movimiento, COALESCE(SUM(cm.amount), 0) AS total_movido FROM public.cash_movement AS cm JOIN public.cash_session AS cs ON cm.session_id = cs.id WHERE cm.created_at >= CAST('2026-03-01' AS DATE) AND cm.created_at < CAST('2026-04-01' AS DATE) GROUP BY cm.type LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "tipo_movimiento": "INCOME",
    "total_movido": "120.00"
  },
  {
    "tipo_movimiento": "EXPENSE",
    "total_movido": "45.00"
  }
]
```

</details>

<details><summary>TEST-091 — EX=True, VES=0.98</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=0.97590399999999999 -->

**Pregunta**

¿Cuál fue el importe de los egresos manuales de caja, desglosado por caja registradora, en marzo de 2026?

**SQL gold**

```sql
SELECT cr.name AS caja, SUM(cm.amount) AS egresos FROM cash_movement cm JOIN cash_session cs ON cs.id = cm.session_id JOIN cash_register cr ON cr.id = cs.cash_register_id WHERE cm.type = 'EXPENSE' AND cm.created_at >= DATE '2026-03-01' AND cm.created_at < DATE '2026-04-01' GROUP BY cr.id, cr.name ORDER BY egresos DESC LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "caja": "Caja de Prueba",
    "egresos": "45.00"
  }
]
```

**SQL generada**

```sql
SELECT cr.name AS caja_registradora, COALESCE(SUM(cm.amount), 0) AS total_egresos_manual FROM public.cash_movement AS cm JOIN public.cash_session AS cs ON cm.session_id = cs.id JOIN public.cash_register AS cr ON cs.cash_register_id = cr.id WHERE cm.type = 'EXPENSE' AND cm.created_at >= CAST('2026-03-01' AS DATE) AND cm.created_at < CAST('2026-04-01' AS DATE) GROUP BY cr.name ORDER BY caja_registradora LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "caja_registradora": "Caja de Prueba",
    "total_egresos_manual": "45.00"
  }
]
```

</details>

<details><summary>TEST-092 — EX=True, VES=1.00</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=1 -->

**Pregunta**

¿Cuántos movimientos y qué cantidad hubo por tipo de movimiento de inventario en marzo de 2026?

**SQL gold**

```sql
SELECT im.movement_type, COUNT(*) AS movimientos, SUM(im.quantity) AS cantidad FROM inventory_movement im WHERE im.moved_at >= DATE '2026-03-01' AND im.moved_at < DATE '2026-04-01' GROUP BY im.movement_type ORDER BY movimientos DESC LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "movement_type": "Purchase",
    "movimientos": 1,
    "cantidad": "20.00"
  },
  {
    "movement_type": "Sale",
    "movimientos": 1,
    "cantidad": "2.00"
  },
  {
    "movement_type": "Shrinkage",
    "movimientos": 1,
    "cantidad": "1.00"
  },
  {
    "movement_type": "Adjustment",
    "movimientos": 1,
    "cantidad": "3.00"
  }
]
```

**SQL generada**

```sql
SELECT im.movement_type AS tipo_movimiento, COUNT(*) AS cantidad_movimientos, COALESCE(SUM(im.quantity), 0) AS total_cantidad FROM public.inventory_movement AS im WHERE im.moved_at >= CAST('2026-03-01' AS DATE) AND im.moved_at < CAST('2026-04-01' AS DATE) GROUP BY im.movement_type LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "tipo_movimiento": "Purchase",
    "cantidad_movimientos": "1",
    "total_cantidad": "20.00"
  },
  {
    "tipo_movimiento": "Sale",
    "cantidad_movimientos": "1",
    "total_cantidad": "2.00"
  },
  {
    "tipo_movimiento": "Shrinkage",
    "cantidad_movimientos": "1",
    "total_cantidad": "1.00"
  },
  {
    "tipo_movimiento": "Adjustment",
    "cantidad_movimientos": "1",
    "total_cantidad": "3.00"
  }
]
```

</details>

<details><summary>TEST-093 — EX=True, VES=1.00</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=1 -->

**Pregunta**

¿Qué productos tuvieron salidas por venta y cuántas unidades en marzo de 2026?

**SQL gold**

```sql
SELECT p.name, SUM(im.quantity) AS cantidad FROM inventory_movement im JOIN product p ON p.id = im.product_id WHERE im.movement_type = 'Sale' AND im.moved_at >= DATE '2026-03-01' AND im.moved_at < DATE '2026-04-01' GROUP BY p.id, p.name ORDER BY cantidad DESC LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "name": "Pollo a la brasa de prueba",
    "cantidad": "2.00"
  }
]
```

**SQL generada**

```sql
SELECT p.name AS producto, COALESCE(SUM(im.quantity), 0) AS unidades FROM public.inventory_movement AS im JOIN public.product AS p ON im.product_id = p.id WHERE im.movement_type = 'Sale' AND im.moved_at >= CAST('2026-03-01' AS DATE) AND im.moved_at < CAST('2026-04-01' AS DATE) GROUP BY p.name LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "producto": "Pollo a la brasa de prueba",
    "unidades": "2.00"
  }
]
```

</details>

<details><summary>TEST-094 — EX=True, VES=0.96</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=0.96302299999999996 -->

**Pregunta**

¿Qué productos tuvieron mermas y qué cantidad en marzo de 2026?

**SQL gold**

```sql
SELECT p.name, SUM(im.quantity) AS cantidad FROM inventory_movement im JOIN product p ON p.id = im.product_id WHERE im.movement_type = 'Shrinkage' AND im.moved_at >= DATE '2026-03-01' AND im.moved_at < DATE '2026-04-01' GROUP BY p.id, p.name ORDER BY cantidad DESC LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "name": "Pollo entero de prueba",
    "cantidad": "1.00"
  }
]
```

**SQL generada**

```sql
SELECT p.name AS producto, COALESCE(SUM(im.quantity), 0) AS cantidad_merma FROM public.inventory_movement AS im JOIN public.product AS p ON im.product_id = p.id WHERE im.movement_type = 'Shrinkage' AND im.moved_at >= CAST('2026-03-01' AS DATE) AND im.moved_at < CAST('2026-04-01' AS DATE) GROUP BY p.name LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "producto": "Pollo entero de prueba",
    "cantidad_merma": "1.00"
  }
]
```

</details>

<details><summary>TEST-095 — EX=True, VES=1.00</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=1 -->

**Pregunta**

¿Qué insumos ingresaron por compras y en qué cantidad durante marzo de 2026?

**SQL gold**

```sql
SELECT p.name, SUM(im.quantity) AS cantidad FROM inventory_movement im JOIN product p ON p.id = im.product_id WHERE im.movement_type = 'Purchase' AND im.moved_at >= DATE '2026-03-01' AND im.moved_at < DATE '2026-04-01' GROUP BY p.id, p.name ORDER BY cantidad DESC LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "name": "Pollo entero de prueba",
    "cantidad": "20.00"
  }
]
```

**SQL generada**

```sql
SELECT p.name AS producto, COALESCE(SUM(im.quantity), 0) AS cantidad_ingresada FROM public.inventory_movement AS im JOIN public.product AS p ON im.product_id = p.id WHERE im.movement_type = 'Purchase' AND im.moved_at >= CAST('2026-03-01' AS DATE) AND im.moved_at < CAST('2026-04-01' AS DATE) GROUP BY p.name ORDER BY cantidad_ingresada DESC LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "producto": "Pollo entero de prueba",
    "cantidad_ingresada": "20.00"
  }
]
```

</details>

<details><summary>TEST-096 — EX=True, VES=1.00</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=1 -->

**Pregunta**

¿Cuántas transformaciones no anuladas hubo en marzo de 2026?

**SQL gold**

```sql
SELECT COUNT(*) AS total FROM transformation t WHERE t.annulled = FALSE AND t.date >= DATE '2026-03-01' AND t.date < DATE '2026-04-01' LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "total": 1
  }
]
```

**SQL generada**

```sql
SELECT COUNT(*) AS total_transformaciones FROM public.transformation AS t WHERE t.annulled = FALSE AND t.date >= CAST('2026-03-01' AS DATE) AND t.date < CAST('2026-04-01' AS DATE) LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "total_transformaciones": "1"
  }
]
```

</details>

<details><summary>TEST-097 — EX=True, VES=1.00</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=1 -->

**Pregunta**

¿Qué cantidades de tipo Consumo y Producido hubo en transformaciones no anuladas durante marzo de 2026?

**SQL gold**

```sql
SELECT ti.item_type, SUM(ti.quantity) AS cantidad FROM transformation t JOIN transformation_item ti ON ti.transformation_id = t.id WHERE t.annulled = FALSE AND t.date >= DATE '2026-03-01' AND t.date < DATE '2026-04-01' GROUP BY ti.item_type ORDER BY ti.item_type LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "item_type": "Consumo",
    "cantidad": "5.00"
  },
  {
    "item_type": "Producido",
    "cantidad": "2.00"
  }
]
```

**SQL generada**

```sql
SELECT ti.item_type AS tipo, SUM(ti.quantity) AS total_cantidad FROM public.transformation_item AS ti JOIN public.transformation AS t ON ti.transformation_id = t.id WHERE t.annulled = FALSE AND t.date >= CAST('2026-03-01' AS DATE) AND t.date < CAST('2026-04-01' AS DATE) AND ti.item_type IN ('Consumo', 'Producido') GROUP BY ti.item_type LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "tipo": "Consumo",
    "total_cantidad": "5.00"
  },
  {
    "tipo": "Producido",
    "total_cantidad": "2.00"
  }
]
```

</details>

<details><summary>TEST-098 — EX=True, VES=1.00</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=0.99663599999999997 -->

**Pregunta**

¿Qué productos tuvieron ajustes de inventario y en qué cantidad en marzo de 2026?

**SQL gold**

```sql
SELECT p.name, SUM(im.quantity) AS cantidad FROM inventory_movement im JOIN product p ON p.id = im.product_id WHERE im.movement_type = 'Adjustment' AND im.moved_at >= DATE '2026-03-01' AND im.moved_at < DATE '2026-04-01' GROUP BY p.id, p.name ORDER BY cantidad DESC LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "name": "Pollo entero de prueba",
    "cantidad": "3.00"
  }
]
```

**SQL generada**

```sql
SELECT p.name AS producto, SUM(im.quantity) AS cantidad FROM public.inventory_movement AS im JOIN public.product AS p ON im.product_id = p.id WHERE im.movement_type = 'Adjustment' AND im.moved_at >= CAST('2026-03-01' AS DATE) AND im.moved_at < CAST('2026-04-01' AS DATE) GROUP BY p.name LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "producto": "Pollo entero de prueba",
    "cantidad": "3.00"
  }
]
```

</details>

<details><summary>TEST-099 — EX=True, VES=0.99</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=0.99055199999999999 -->

**Pregunta**

¿Cuánto sumaron el debe y el haber de los asientos registrados en marzo de 2026?

**SQL gold**

```sql
SELECT COALESCE(SUM(jed.debit), 0) AS total_debe, COALESCE(SUM(jed.credit), 0) AS total_haber FROM journal_entry je JOIN journal_entry_detail jed ON jed.entry_id = je.id WHERE je.status = TRUE AND je.entry_date >= DATE '2026-03-01' AND je.entry_date < DATE '2026-04-01' LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "total_debe": "0",
    "total_haber": "0"
  }
]
```

**SQL generada**

```sql
SELECT COALESCE(SUM(jed.debit), 0) AS total_debe, COALESCE(SUM(jed.credit), 0) AS total_haber FROM public.journal_entry_detail AS jed JOIN public.journal_entry AS je ON jed.entry_id = je.id WHERE (je.entry_date >= CAST('2026-03-01' AS DATE) AND je.entry_date < CAST('2026-04-01' AS DATE)) AND je.status = TRUE LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "total_debe": "0",
    "total_haber": "0"
  }
]
```

</details>

<details><summary>TEST-100 — EX=True, VES=0.97</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=0.97480299999999998 -->

**Pregunta**

¿Cuál fue el saldo neto por cuenta contable en marzo de 2026?

**SQL gold**

```sql
SELECT aa.code, aa.name, SUM(jed.debit) - SUM(jed.credit) AS saldo FROM journal_entry je JOIN journal_entry_detail jed ON jed.entry_id = je.id JOIN accounting_account aa ON aa.id = jed.account_id WHERE je.status = TRUE AND je.entry_date >= DATE '2026-03-01' AND je.entry_date < DATE '2026-04-01' GROUP BY aa.id, aa.code, aa.name ORDER BY aa.code LIMIT 50
```

**Respuesta SQL gold**

```json
[]
```

**SQL generada**

```sql
SELECT aa.code AS cuenta_codigo, aa.name AS cuenta_nombre, COALESCE(SUM(jed.debit), 0) - COALESCE(SUM(jed.credit), 0) AS saldo_neto FROM public.journal_entry AS je JOIN public.journal_entry_detail AS jed ON jed.entry_id = je.id JOIN public.accounting_account AS aa ON jed.account_id = aa.id WHERE (je.entry_date >= CAST('2026-03-01' AS DATE) AND je.entry_date < CAST('2026-04-01' AS DATE)) AND je.status = TRUE GROUP BY aa.code, aa.name ORDER BY cuenta_codigo LIMIT 50
```

**Respuesta SQL generada**

```json
[]
```

</details>

<details><summary>TEST-101 — EX=True, VES=0.75</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=0.75060800000000005 -->

**Pregunta**

¿Cuántos asientos registrados hubo por diario en marzo de 2026?

**SQL gold**

```sql
SELECT je.book, COUNT(*) AS total FROM journal_entry je WHERE je.status = TRUE AND je.entry_date >= DATE '2026-03-01' AND je.entry_date < DATE '2026-04-01' GROUP BY je.book ORDER BY total DESC LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "book": "Diario",
    "total": 1
  }
]
```

**SQL generada**

```sql
SELECT je.book AS diario, COUNT(*) AS total_asientos FROM public.journal_entry AS je WHERE (je.entry_date >= CAST('2026-03-01' AS DATE) AND je.entry_date < CAST('2026-04-01' AS DATE)) AND je.status = TRUE GROUP BY je.book LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "diario": "Diario",
    "total_asientos": "1"
  }
]
```

</details>

<details><summary>TEST-102 — EX=True, VES=0.98</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=0.97518099999999996 -->

**Pregunta**

¿Qué asientos registrados no cuadraron entre debe y haber en marzo de 2026? Indica el código, la fecha, el total al debe y el total al haber de cada asiento.

**SQL gold**

```sql
SELECT je.code, je.entry_date, SUM(jed.debit) AS total_debe, SUM(jed.credit) AS total_haber FROM journal_entry je JOIN journal_entry_detail jed ON jed.entry_id = je.id WHERE je.status = TRUE AND je.entry_date >= DATE '2026-03-01' AND je.entry_date < DATE '2026-04-01' GROUP BY je.id, je.code, je.entry_date HAVING ABS(SUM(jed.debit) - SUM(jed.credit)) > 0.01 ORDER BY je.entry_date DESC LIMIT 50
```

**Respuesta SQL gold**

```json
[]
```

**SQL generada**

```sql
SELECT je.code AS codigo, je.entry_date AS fecha, COALESCE(SUM(jed.debit), 0) AS total_debe, COALESCE(SUM(jed.credit), 0) AS total_haber FROM public.journal_entry AS je JOIN public.journal_entry_detail AS jed ON jed.entry_id = je.id WHERE (je.entry_date >= CAST('2026-03-01' AS DATE) AND je.entry_date < CAST('2026-04-01' AS DATE)) AND je.status = TRUE GROUP BY je.id, je.code, je.entry_date HAVING ABS(COALESCE(SUM(jed.debit), 0) - COALESCE(SUM(jed.credit), 0)) > 0.01 LIMIT 50
```

**Respuesta SQL generada**

```json
[]
```

</details>

<details><summary>TEST-103 — EX=False, VES=0.00</summary>

<!-- sql-agent-case exact=false succeeded=false accuracy=false ves=0 -->

**Pregunta**

¿Cuál fue el saldo neto del elemento contable 3 en marzo de 2026?

**SQL gold**

```sql
SELECT COALESCE(SUM(jed.debit), 0) - COALESCE(SUM(jed.credit), 0) AS saldo FROM journal_entry je JOIN journal_entry_detail jed ON jed.entry_id = je.id JOIN accounting_account aa ON aa.id = jed.account_id WHERE je.status = TRUE AND aa.code LIKE '3%' AND je.entry_date >= DATE '2026-03-01' AND je.entry_date < DATE '2026-04-01' LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "saldo": "0"
  }
]
```

**SQL generada**

```sql
[SIN SQL]
```

**Respuesta SQL generada**

```json
[NO EJECUTADA]
```

</details>

<details><summary>TEST-104 — EX=True, VES=0.98</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=0.98439200000000004 -->

**Pregunta**

¿Cuánto sumaron el debe y el haber por tipo de cuenta en marzo de 2026?

**SQL gold**

```sql
SELECT aa.type, SUM(jed.debit) AS total_debe, SUM(jed.credit) AS total_haber FROM journal_entry je JOIN journal_entry_detail jed ON jed.entry_id = je.id JOIN accounting_account aa ON aa.id = jed.account_id WHERE je.status = TRUE AND je.entry_date >= DATE '2026-03-01' AND je.entry_date < DATE '2026-04-01' GROUP BY aa.type ORDER BY aa.type LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "type": "Activo",
    "total_debe": "0.00",
    "total_haber": "100.00"
  },
  {
    "type": "Pasivo",
    "total_debe": "100.00",
    "total_haber": "0.00"
  }
]
```

**SQL generada**

```sql
SELECT aa.type AS tipo, COALESCE(SUM(jed.debit), 0) AS total_debe, COALESCE(SUM(jed.credit), 0) AS total_haber FROM public.journal_entry_detail AS jed JOIN public.journal_entry AS je ON jed.entry_id = je.id JOIN public.accounting_account AS aa ON jed.account_id = aa.id WHERE (je.entry_date >= CAST('2026-03-01' AS DATE) AND je.entry_date < CAST('2026-04-01' AS DATE)) AND je.status = TRUE GROUP BY aa.type LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "tipo": "Activo",
    "total_debe": "0.00",
    "total_haber": "100.00"
  },
  {
    "tipo": "Pasivo",
    "total_debe": "100.00",
    "total_haber": "0.00"
  }
]
```

</details>

<details><summary>TEST-105 — EX=True, VES=0.99</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=0.98621700000000001 -->

**Pregunta**

¿Cuántos periodos contables con estado abierto estuvieron vigentes en algún momento de marzo de 2026?

**SQL gold**

```sql
SELECT COUNT(*) AS total FROM accounting_period ap WHERE ap.status = 'OPEN' AND ap.start_date < DATE '2026-04-01' AND ap.end_date >= DATE '2026-03-01' LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "total": 1
  }
]
```

**SQL generada**

```sql
SELECT COUNT(*) AS periodos_abiertos FROM public.accounting_period AS ap WHERE ap.status = 'OPEN' AND ap.start_date < CAST('2026-04-01' AS DATE) AND ap.end_date >= CAST('2026-03-01' AS DATE) LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "periodos_abiertos": "1"
  }
]
```

</details>

<details><summary>TEST-106 — EX=True, VES=0.98</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=0.98044500000000001 -->

**Pregunta**

¿Cuál fue el importe total de los comprobantes emitidos en abril de 2026?

**SQL gold**

```sql
SELECT COALESCE(SUM(si.total_amount), 0) AS total FROM sales_invoice si WHERE si.status = 'Issued' AND si.issued_at >= DATE '2026-04-01' AND si.issued_at < DATE '2026-05-01' LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "total": "165.00"
  }
]
```

**SQL generada**

```sql
SELECT COALESCE(SUM(si.total_amount), 0) AS total_importe FROM public.sales_invoice AS si WHERE si.issued_at >= CAST('2026-04-01' AS DATE) AND si.issued_at < CAST('2026-05-01' AS DATE) LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "total_importe": "165.00"
  }
]
```

</details>

<details><summary>TEST-107 — EX=True, VES=0.99</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=0.99118399999999995 -->

**Pregunta**

¿Cuánto se facturó por cada tipo de comprobante en abril de 2026?

**SQL gold**

```sql
SELECT si.voucher_type, SUM(si.total_amount) AS total FROM sales_invoice si WHERE si.status = 'Issued' AND si.issued_at >= DATE '2026-04-01' AND si.issued_at < DATE '2026-05-01' GROUP BY si.voucher_type ORDER BY total DESC LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "voucher_type": "Boleta",
    "total": "110.00"
  },
  {
    "voucher_type": "Factura",
    "total": "55.00"
  }
]
```

**SQL generada**

```sql
SELECT si.voucher_type AS tipo_comprobante, SUM(si.total_amount) AS total_facturado FROM public.sales_invoice AS si WHERE si.issued_at >= CAST('2026-04-01' AS DATE) AND si.issued_at < CAST('2026-05-01' AS DATE) GROUP BY si.voucher_type LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "tipo_comprobante": "Boleta",
    "total_facturado": "110.00"
  },
  {
    "tipo_comprobante": "Factura",
    "total_facturado": "55.00"
  }
]
```

</details>

<details><summary>TEST-108 — EX=True, VES=0.95</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=0.95363399999999998 -->

**Pregunta**

¿Cuánto se cobró por cada medio de pago en abril de 2026?

**SQL gold**

```sql
SELECT pt.name AS medio, SUM(sp.amount) AS total FROM sales_payment sp JOIN payment_type pt ON pt.id = sp.payment_type_id WHERE sp.paid_at >= DATE '2026-04-01' AND sp.paid_at < DATE '2026-05-01' GROUP BY pt.id, pt.name ORDER BY total DESC LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "medio": "Tarjeta",
    "total": "95.00"
  },
  {
    "medio": "Efectivo",
    "total": "70.00"
  }
]
```

**SQL generada**

```sql
SELECT pt.name AS medio_pago, COALESCE(SUM(sp.amount), 0) AS total_cobrado FROM public.sales_payment AS sp JOIN public.payment_type AS pt ON sp.payment_type_id = pt.id WHERE sp.paid_at >= CAST('2026-04-01' AS DATE) AND sp.paid_at < CAST('2026-05-01' AS DATE) GROUP BY pt.name ORDER BY total_cobrado DESC LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "medio_pago": "Tarjeta",
    "total_cobrado": "95.00"
  },
  {
    "medio_pago": "Efectivo",
    "total_cobrado": "70.00"
  }
]
```

</details>

<details><summary>TEST-109 — EX=True, VES=1.00</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=1 -->

**Pregunta**

¿Cuántos pedidos cerrados para llevar hubo en abril de 2026?

**SQL gold**

```sql
SELECT COUNT(*) AS total FROM sales_order so WHERE so.order_type = 'Llevar' AND so.status = 'Closed' AND so.ordered_at >= DATE '2026-04-01' AND so.ordered_at < DATE '2026-05-01' LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "total": 1
  }
]
```

**SQL generada**

```sql
SELECT COUNT(*) AS total_pedidos_cerrados_para_llevar FROM public.sales_order AS so WHERE so.order_type = 'Llevar' AND so.status = 'Closed' AND so.ordered_at >= CAST('2026-04-01 00:00:00' AS TIMESTAMP) AND so.ordered_at < CAST('2026-05-01 00:00:00' AS TIMESTAMP) LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "total_pedidos_cerrados_para_llevar": "1"
  }
]
```

</details>

<details><summary>TEST-110 — EX=True, VES=1.00</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=1 -->

**Pregunta**

¿Qué productos vendieron más unidades en pedidos cerrados durante abril de 2026?

**SQL gold**

```sql
SELECT p.name, SUM(oi.quantity) AS unidades FROM sales_order so JOIN order_item oi ON oi.order_id = so.id JOIN product p ON p.id = oi.product_id WHERE so.status = 'Closed' AND p.sellable = TRUE AND so.ordered_at >= DATE '2026-04-01' AND so.ordered_at < DATE '2026-05-01' GROUP BY p.id, p.name ORDER BY unidades DESC LIMIT 5
```

**Respuesta SQL gold**

```json
[
  {
    "name": "Pollo a la brasa de prueba",
    "unidades": 3
  }
]
```

**SQL generada**

```sql
SELECT p.name AS producto, SUM(oi.quantity) AS unidades_vendidas FROM public.sales_order AS so JOIN public.order_item AS oi ON oi.order_id = so.id JOIN public.product AS p ON p.id = oi.product_id WHERE so.status = 'Closed' AND so.ordered_at >= CAST('2026-04-01' AS DATE) AND so.ordered_at < CAST('2026-05-01' AS DATE) GROUP BY p.name ORDER BY unidades_vendidas DESC LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "producto": "Pollo a la brasa de prueba",
    "unidades_vendidas": "3"
  }
]
```

</details>

<details><summary>TEST-111 — EX=True, VES=1.00</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=1 -->

**Pregunta**

¿Cuál fue el total vendido por canal de pedido en abril de 2026?

**SQL gold**

```sql
SELECT so.order_type, SUM(oi.subtotal) AS total FROM sales_order so JOIN order_item oi ON oi.order_id = so.id WHERE so.status = 'Closed' AND so.ordered_at >= DATE '2026-04-01' AND so.ordered_at < DATE '2026-05-01' GROUP BY so.order_type ORDER BY total DESC LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "order_type": "Mesa",
    "total": "110.00"
  },
  {
    "order_type": "Llevar",
    "total": "55.00"
  }
]
```

**SQL generada**

```sql
SELECT so.order_type AS canal, COALESCE(SUM(si.total_amount), 0) AS total_vendido FROM public.sales_invoice AS si JOIN public.sales_order AS so ON si.order_id = so.id WHERE si.issued_at >= CAST('2026-04-01' AS DATE) AND si.issued_at < CAST('2026-05-01' AS DATE) GROUP BY so.order_type LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "canal": "Llevar",
    "total_vendido": "55.00"
  },
  {
    "canal": "Mesa",
    "total_vendido": "110.00"
  }
]
```

</details>

<details><summary>TEST-112 — EX=True, VES=0.99</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=0.98982899999999996 -->

**Pregunta**

¿Cuántos pedidos cerrados se atendieron en cada mesa durante abril de 2026?

**SQL gold**

```sql
SELECT dt.number AS mesa, COUNT(DISTINCT so.id) AS pedidos FROM sales_order so JOIN order_table ot ON ot.order_id = so.id JOIN dining_table dt ON dt.id = ot.table_id WHERE so.status = 'Closed' AND so.order_type = 'Mesa' AND so.ordered_at >= DATE '2026-04-01' AND so.ordered_at < DATE '2026-05-01' GROUP BY dt.id, dt.number ORDER BY dt.number LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "mesa": 99,
    "pedidos": 1
  }
]
```

**SQL generada**

```sql
SELECT dt.number AS mesa, COUNT(*) AS pedidos_cerrados FROM public.sales_order AS so JOIN public.order_table AS ot ON ot.order_id = so.id JOIN public.dining_table AS dt ON dt.id = ot.table_id WHERE so.status = 'Closed' AND so.ordered_at >= CAST('2026-04-01' AS DATE) AND so.ordered_at < CAST('2026-05-01' AS DATE) GROUP BY dt.number ORDER BY mesa LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "mesa": "99",
    "pedidos_cerrados": "1"
  }
]
```

</details>

<details><summary>TEST-113 — EX=False, VES=0.00</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=false ves=0 -->

**Pregunta**

¿Cuál fue el total de facturas de compra activas en abril de 2026?

**SQL gold**

```sql
SELECT COALESCE(SUM(pi.total_amount), 0) AS total FROM purchase_invoice pi WHERE pi.active = TRUE AND pi.issued_at >= DATE '2026-04-01' AND pi.issued_at < DATE '2026-05-01' LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "total": "236.00"
  }
]
```

**SQL generada**

```sql
SELECT COUNT(*) AS total_facturas FROM public.purchase_invoice AS pi WHERE pi.active = TRUE AND pi.issued_at >= CAST('2026-04-01' AS DATE) AND pi.issued_at < CAST('2026-05-01' AS DATE) LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "total_facturas": "1"
  }
]
```

</details>

<details><summary>TEST-114 — EX=True, VES=0.98</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=0.97738400000000003 -->

**Pregunta**

¿Cuánto se compró a cada proveedor en abril de 2026?

**SQL gold**

```sql
SELECT s.business_name AS proveedor, SUM(pi.total_amount) AS total FROM purchase_invoice pi JOIN supplier s ON s.id = pi.supplier_id WHERE pi.active = TRUE AND pi.issued_at >= DATE '2026-04-01' AND pi.issued_at < DATE '2026-05-01' GROUP BY s.id, s.business_name ORDER BY total DESC LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "proveedor": "Avícola Buen Sabor de Prueba",
    "total": "236.00"
  }
]
```

**SQL generada**

```sql
SELECT s.business_name AS proveedor, COALESCE(SUM(pi.total_amount), 0) AS total_comprado FROM public.purchase_invoice AS pi JOIN public.supplier AS s ON pi.supplier_id = s.id WHERE pi.issued_at >= CAST('2026-04-01' AS DATE) AND pi.issued_at < CAST('2026-05-01' AS DATE) GROUP BY s.business_name ORDER BY total_comprado DESC LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "proveedor": "Avícola Buen Sabor de Prueba",
    "total_comprado": "236.00"
  }
]
```

</details>

<details><summary>TEST-115 — EX=True, VES=1.00</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=1 -->

**Pregunta**

¿Cuánto se pagó por cada medio de pago a proveedores en abril de 2026?

**SQL gold**

```sql
SELECT pt.name AS medio, SUM(pp.amount) AS total FROM purchase_payment pp JOIN payment_type pt ON pt.id = pp.payment_type_id WHERE pp.paid_at >= DATE '2026-04-01' AND pp.paid_at < DATE '2026-05-01' GROUP BY pt.id, pt.name ORDER BY total DESC LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "medio": "Efectivo",
    "total": "100.00"
  }
]
```

**SQL generada**

```sql
SELECT pt.name AS medio_pago, COALESCE(SUM(pp.amount), 0) AS total_pagado FROM public.purchase_payment AS pp JOIN public.purchase_invoice AS pi ON pp.purchase_invoice_id = pi.id JOIN public.payment_type AS pt ON pp.payment_type_id = pt.id WHERE pi.issued_at >= CAST('2026-04-01' AS DATE) AND pi.issued_at < CAST('2026-05-01' AS DATE) GROUP BY pt.name LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "medio_pago": "Efectivo",
    "total_pagado": "100.00"
  }
]
```

</details>

<details><summary>TEST-116 — EX=True, VES=1.00</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=1 -->

**Pregunta**

¿Cuánto se gastó por categoría en compras informales durante abril de 2026?

**SQL gold**

```sql
SELECT ip.expense_category, SUM(ip.amount_paid) AS total FROM informal_purchase ip WHERE ip.annulled = FALSE AND ip.date >= DATE '2026-04-01' AND ip.date < DATE '2026-05-01' GROUP BY ip.expense_category ORDER BY total DESC LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "expense_category": "CleaningSupplies",
    "total": "38.00"
  }
]
```

**SQL generada**

```sql
SELECT ip.expense_category AS categoria, COALESCE(SUM(ip.amount_paid), 0) AS total_gastado FROM public.informal_purchase AS ip WHERE ip.date >= CAST('2026-04-01' AS DATE) AND ip.date < CAST('2026-05-01' AS DATE) GROUP BY ip.expense_category LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "categoria": "CleaningSupplies",
    "total_gastado": "38.00"
  }
]
```

</details>

<details><summary>TEST-117 — EX=True, VES=1.00</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=1 -->

**Pregunta**

¿Cuántas órdenes de compra hubo por estado en abril de 2026?

**SQL gold**

```sql
SELECT po.status, COUNT(*) AS total FROM purchase_order po WHERE po.issued_at >= DATE '2026-04-01' AND po.issued_at < DATE '2026-05-01' GROUP BY po.status ORDER BY total DESC LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "status": "Pending",
    "total": 1
  },
  {
    "status": "FullyReceived",
    "total": 1
  }
]
```

**SQL generada**

```sql
SELECT po.status AS estado, COUNT(*) AS total_ordenes FROM public.purchase_order AS po WHERE po.issued_at >= CAST('2026-04-01' AS DATE) AND po.issued_at < CAST('2026-05-01' AS DATE) GROUP BY po.status LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "estado": "Pending",
    "total_ordenes": "1"
  },
  {
    "estado": "FullyReceived",
    "total_ordenes": "1"
  }
]
```

</details>

<details><summary>TEST-118 — EX=True, VES=1.00</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=0.99739299999999997 -->

**Pregunta**

¿Cuántas unidades recibidas hubo por producto en órdenes de compra de abril de 2026?

**SQL gold**

```sql
SELECT p.name, SUM(poi.quantity_received) AS unidades FROM purchase_order po JOIN purchase_order_item poi ON poi.purchase_order_id = po.id JOIN product p ON p.id = poi.product_id WHERE po.issued_at >= DATE '2026-04-01' AND po.issued_at < DATE '2026-05-01' GROUP BY p.id, p.name ORDER BY unidades DESC LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "name": "Pollo entero de prueba",
    "unidades": "20.00"
  }
]
```

**SQL generada**

```sql
SELECT p.id AS producto_id, p.name AS producto_nombre, COALESCE(SUM(poi.quantity_received), 0) AS unidades_recibidas FROM public.purchase_order_item AS poi JOIN public.purchase_order AS po ON poi.purchase_order_id = po.id JOIN public.product AS p ON poi.product_id = p.id WHERE po.issued_at >= CAST('2026-04-01' AS DATE) AND po.issued_at < CAST('2026-05-01' AS DATE) GROUP BY p.id, p.name LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "producto_id": "21",
    "producto_nombre": "Pollo entero de prueba",
    "unidades_recibidas": "20.00"
  }
]
```

</details>

<details><summary>TEST-119 — EX=True, VES=0.90</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=0.90406299999999995 -->

**Pregunta**

¿Qué facturas de compra activas tienen saldo pendiente en abril de 2026? Indica el proveedor, la serie, el número y el saldo pendiente de cada factura.

**SQL gold**

```sql
SELECT s.business_name AS proveedor, pi.series, pi.number, pi.total_amount - COALESCE(SUM(pp.amount), 0) AS saldo_pendiente FROM purchase_invoice pi JOIN supplier s ON s.id = pi.supplier_id LEFT JOIN purchase_payment pp ON pp.purchase_invoice_id = pi.id WHERE pi.active = TRUE AND pi.issued_at >= DATE '2026-04-01' AND pi.issued_at < DATE '2026-05-01' GROUP BY s.id, s.business_name, pi.id, pi.series, pi.number, pi.total_amount HAVING pi.total_amount - COALESCE(SUM(pp.amount), 0) > 0 ORDER BY saldo_pendiente DESC LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "proveedor": "Avícola Buen Sabor de Prueba",
    "series": "F026",
    "number": 990004,
    "saldo_pendiente": "136.00"
  }
]
```

**SQL generada**

```sql
SELECT s.business_name AS proveedor, pi.series AS series, pi.number AS number, (pi.total_amount - COALESCE(SUM(pp.amount), 0)) AS saldo_pendiente FROM public.purchase_invoice AS pi JOIN public.supplier AS s ON pi.supplier_id = s.id LEFT JOIN public.purchase_payment AS pp ON pp.purchase_invoice_id = pi.id WHERE pi.active = TRUE AND pi.issued_at >= CAST('2026-04-01' AS DATE) AND pi.issued_at < CAST('2026-05-01' AS DATE) GROUP BY s.business_name, pi.series, pi.number, pi.total_amount HAVING (pi.total_amount - COALESCE(SUM(pp.amount), 0)) > 0 LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "proveedor": "Avícola Buen Sabor de Prueba",
    "series": "F026",
    "number": "990004",
    "saldo_pendiente": "136.00"
  }
]
```

</details>

<details><summary>TEST-120 — EX=True, VES=0.98</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=0.97996700000000003 -->

**Pregunta**

¿Cuál fue el total de egresos de caja en abril de 2026?

**SQL gold**

```sql
SELECT COALESCE(SUM(cm.amount), 0) AS total FROM cash_movement cm WHERE cm.type = 'EXPENSE' AND cm.created_at >= DATE '2026-04-01' AND cm.created_at < DATE '2026-05-01' LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "total": "45.00"
  }
]
```

**SQL generada**

```sql
SELECT COALESCE(SUM(cm.amount), 0) AS total_egresos FROM public.cash_movement AS cm WHERE cm.type = 'EXPENSE' AND cm.created_at >= CAST('2026-04-01' AS DATE) AND cm.created_at < CAST('2026-05-01' AS DATE) LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "total_egresos": "45.00"
  }
]
```

</details>

<details><summary>TEST-121 — EX=False, VES=0.00</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=false ves=0 -->

**Pregunta**

¿Cuál fue el total de ingresos registrados en caja en abril de 2026?

**SQL gold**

```sql
SELECT COALESCE(SUM(cm.amount), 0) AS total FROM cash_movement cm WHERE cm.type = 'INCOME' AND cm.created_at >= DATE '2026-04-01' AND cm.created_at < DATE '2026-05-01' LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "total": "120.00"
  }
]
```

**SQL generada**

```sql
SELECT COALESCE(SUM(cs.sales_cash), 0) AS total_ingresos_caja FROM public.cash_session AS cs WHERE cs.closed_at >= CAST('2026-04-01' AS DATE) AND cs.closed_at < CAST('2026-05-01' AS DATE) AND cs.status = 'CLOSED' LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "total_ingresos_caja": "850.00"
  }
]
```

</details>

<details><summary>TEST-122 — EX=True, VES=0.91</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=0.909578 -->

**Pregunta**

¿Cuántas sesiones cerradas tuvo cada caja durante abril de 2026?

**SQL gold**

```sql
SELECT cr.name AS caja, COUNT(*) AS sesiones FROM cash_session cs JOIN cash_register cr ON cr.id = cs.cash_register_id WHERE cs.status = 'CLOSED' AND cs.closed_at >= DATE '2026-04-01' AND cs.closed_at < DATE '2026-05-01' GROUP BY cr.id, cr.name ORDER BY sesiones DESC LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "caja": "Caja de Prueba",
    "sesiones": 1
  }
]
```

**SQL generada**

```sql
SELECT cr.name AS caja, COUNT(*) AS sesiones_cerradas FROM public.cash_session AS cs JOIN public.cash_register AS cr ON cs.cash_register_id = cr.id WHERE cs.status = 'CLOSED' AND cs.closed_at >= CAST('2026-04-01' AS DATE) AND cs.closed_at < CAST('2026-05-01' AS DATE) GROUP BY cr.name LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "caja": "Caja de Prueba",
    "sesiones_cerradas": "1"
  }
]
```

</details>

<details><summary>TEST-123 — EX=True, VES=1.00</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=1 -->

**Pregunta**

¿Cuánto se registró en ventas en efectivo y otros medios, desglosado por caja, en las sesiones cerradas durante abril de 2026?

**SQL gold**

```sql
SELECT cr.name AS caja, SUM(cs.sales_cash) AS ventas_efectivo, SUM(cs.sales_other) AS ventas_otros FROM cash_session cs JOIN cash_register cr ON cr.id = cs.cash_register_id WHERE cs.status = 'CLOSED' AND cs.closed_at >= DATE '2026-04-01' AND cs.closed_at < DATE '2026-05-01' GROUP BY cr.id, cr.name ORDER BY caja LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "caja": "Caja de Prueba",
    "ventas_efectivo": "850.00",
    "ventas_otros": "420.00"
  }
]
```

**SQL generada**

```sql
SELECT cr.name AS caja, COALESCE(SUM(cs.sales_cash), 0) AS ventas_efectivo, COALESCE(SUM(cs.sales_other), 0) AS ventas_otros FROM public.cash_session AS cs JOIN public.cash_register AS cr ON cs.cash_register_id = cr.id WHERE cs.status = 'CLOSED' AND cs.closed_at >= CAST('2026-04-01' AS DATE) AND cs.closed_at < CAST('2026-05-01' AS DATE) GROUP BY cr.name LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "caja": "Caja de Prueba",
    "ventas_efectivo": "850.00",
    "ventas_otros": "420.00"
  }
]
```

</details>

<details><summary>TEST-124 — EX=True, VES=0.99</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=0.98633899999999997 -->

**Pregunta**

¿Cuál fue la suma de las diferencias de cierre de las sesiones cerradas en abril de 2026?

**SQL gold**

```sql
SELECT COALESCE(SUM(cs.difference), 0) AS diferencia FROM cash_session cs WHERE cs.status = 'CLOSED' AND cs.closed_at >= DATE '2026-04-01' AND cs.closed_at < DATE '2026-05-01' LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "diferencia": "-5.00"
  }
]
```

**SQL generada**

```sql
SELECT COALESCE(SUM(cs.difference), 0) AS suma_diferencias FROM public.cash_session AS cs WHERE cs.status = 'CLOSED' AND cs.closed_at >= CAST('2026-04-01' AS DATE) AND cs.closed_at < CAST('2026-05-01' AS DATE) LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "suma_diferencias": "-5.00"
  }
]
```

</details>

<details><summary>TEST-125 — EX=True, VES=0.99</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=0.98952300000000004 -->

**Pregunta**

¿Cuánto dinero se movió por tipo de movimiento de caja en abril de 2026?

**SQL gold**

```sql
SELECT cm.type, SUM(cm.amount) AS total FROM cash_movement cm WHERE cm.created_at >= DATE '2026-04-01' AND cm.created_at < DATE '2026-05-01' GROUP BY cm.type ORDER BY total DESC LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "type": "INCOME",
    "total": "120.00"
  },
  {
    "type": "EXPENSE",
    "total": "45.00"
  }
]
```

**SQL generada**

```sql
SELECT cm.type AS type, SUM(cm.amount) AS total_amount FROM public.cash_movement AS cm WHERE cm.created_at >= CAST('2026-04-01' AS DATE) AND cm.created_at < CAST('2026-05-01' AS DATE) GROUP BY cm.type LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "type": "INCOME",
    "total_amount": "120.00"
  },
  {
    "type": "EXPENSE",
    "total_amount": "45.00"
  }
]
```

</details>

<details><summary>TEST-126 — EX=True, VES=0.98</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=0.97739900000000002 -->

**Pregunta**

¿Cuál fue el importe de los egresos manuales de caja, desglosado por caja registradora, en abril de 2026?

**SQL gold**

```sql
SELECT cr.name AS caja, SUM(cm.amount) AS egresos FROM cash_movement cm JOIN cash_session cs ON cs.id = cm.session_id JOIN cash_register cr ON cr.id = cs.cash_register_id WHERE cm.type = 'EXPENSE' AND cm.created_at >= DATE '2026-04-01' AND cm.created_at < DATE '2026-05-01' GROUP BY cr.id, cr.name ORDER BY egresos DESC LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "caja": "Caja de Prueba",
    "egresos": "45.00"
  }
]
```

**SQL generada**

```sql
SELECT cr.name AS caja_registradora, COALESCE(SUM(cm.amount), 0) AS total_egresos FROM public.cash_movement AS cm JOIN public.cash_session AS cs ON cm.session_id = cs.id JOIN public.cash_register AS cr ON cs.cash_register_id = cr.id WHERE cm.type = 'EXPENSE' AND cm.created_at >= CAST('2026-04-01' AS DATE) AND cm.created_at < CAST('2026-05-01' AS DATE) GROUP BY cr.name ORDER BY caja_registradora LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "caja_registradora": "Caja de Prueba",
    "total_egresos": "45.00"
  }
]
```

</details>

<details><summary>TEST-127 — EX=True, VES=1.00</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=1 -->

**Pregunta**

¿Cuántos movimientos y qué cantidad hubo por tipo de movimiento de inventario en abril de 2026?

**SQL gold**

```sql
SELECT im.movement_type, COUNT(*) AS movimientos, SUM(im.quantity) AS cantidad FROM inventory_movement im WHERE im.moved_at >= DATE '2026-04-01' AND im.moved_at < DATE '2026-05-01' GROUP BY im.movement_type ORDER BY movimientos DESC LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "movement_type": "Purchase",
    "movimientos": 1,
    "cantidad": "20.00"
  },
  {
    "movement_type": "Sale",
    "movimientos": 1,
    "cantidad": "2.00"
  },
  {
    "movement_type": "Shrinkage",
    "movimientos": 1,
    "cantidad": "1.00"
  },
  {
    "movement_type": "Adjustment",
    "movimientos": 1,
    "cantidad": "3.00"
  }
]
```

**SQL generada**

```sql
SELECT im.movement_type AS tipo_movimiento, COUNT(*) AS cantidad_movimientos, COALESCE(SUM(im.quantity), 0) AS total_cantidad FROM public.inventory_movement AS im WHERE im.moved_at >= CAST('2026-04-01' AS DATE) AND im.moved_at < CAST('2026-05-01' AS DATE) GROUP BY im.movement_type LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "tipo_movimiento": "Purchase",
    "cantidad_movimientos": "1",
    "total_cantidad": "20.00"
  },
  {
    "tipo_movimiento": "Sale",
    "cantidad_movimientos": "1",
    "total_cantidad": "2.00"
  },
  {
    "tipo_movimiento": "Shrinkage",
    "cantidad_movimientos": "1",
    "total_cantidad": "1.00"
  },
  {
    "tipo_movimiento": "Adjustment",
    "cantidad_movimientos": "1",
    "total_cantidad": "3.00"
  }
]
```

</details>

<details><summary>TEST-128 — EX=True, VES=1.00</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=1 -->

**Pregunta**

¿Qué productos tuvieron salidas por venta y cuántas unidades en abril de 2026?

**SQL gold**

```sql
SELECT p.name, SUM(im.quantity) AS cantidad FROM inventory_movement im JOIN product p ON p.id = im.product_id WHERE im.movement_type = 'Sale' AND im.moved_at >= DATE '2026-04-01' AND im.moved_at < DATE '2026-05-01' GROUP BY p.id, p.name ORDER BY cantidad DESC LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "name": "Pollo a la brasa de prueba",
    "cantidad": "2.00"
  }
]
```

**SQL generada**

```sql
SELECT p.name AS producto, COALESCE(SUM(im.quantity), 0) AS unidades_vendidas FROM public.inventory_movement AS im JOIN public.product AS p ON im.product_id = p.id WHERE im.movement_type = 'Sale' AND im.moved_at >= CAST('2026-04-01' AS DATE) AND im.moved_at < CAST('2026-05-01' AS DATE) GROUP BY p.name ORDER BY unidades_vendidas DESC LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "producto": "Pollo a la brasa de prueba",
    "unidades_vendidas": "2.00"
  }
]
```

</details>

<details><summary>TEST-129 — EX=True, VES=1.00</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=1 -->

**Pregunta**

¿Qué productos tuvieron mermas y qué cantidad en abril de 2026?

**SQL gold**

```sql
SELECT p.name, SUM(im.quantity) AS cantidad FROM inventory_movement im JOIN product p ON p.id = im.product_id WHERE im.movement_type = 'Shrinkage' AND im.moved_at >= DATE '2026-04-01' AND im.moved_at < DATE '2026-05-01' GROUP BY p.id, p.name ORDER BY cantidad DESC LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "name": "Pollo entero de prueba",
    "cantidad": "1.00"
  }
]
```

**SQL generada**

```sql
SELECT p.name AS producto, COALESCE(SUM(im.quantity), 0) AS cantidad FROM public.inventory_movement AS im JOIN public.product AS p ON im.product_id = p.id WHERE im.movement_type = 'Shrinkage' AND im.moved_at >= CAST('2026-04-01' AS DATE) AND im.moved_at < CAST('2026-05-01' AS DATE) GROUP BY p.name LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "producto": "Pollo entero de prueba",
    "cantidad": "1.00"
  }
]
```

</details>

<details><summary>TEST-130 — EX=True, VES=1.00</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=1 -->

**Pregunta**

¿Qué insumos ingresaron por compras y en qué cantidad durante abril de 2026?

**SQL gold**

```sql
SELECT p.name, SUM(im.quantity) AS cantidad FROM inventory_movement im JOIN product p ON p.id = im.product_id WHERE im.movement_type = 'Purchase' AND im.moved_at >= DATE '2026-04-01' AND im.moved_at < DATE '2026-05-01' GROUP BY p.id, p.name ORDER BY cantidad DESC LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "name": "Pollo entero de prueba",
    "cantidad": "20.00"
  }
]
```

**SQL generada**

```sql
SELECT p.name AS insumo, COALESCE(SUM(im.quantity), 0) AS cantidad FROM public.inventory_movement AS im JOIN public.product AS p ON im.product_id = p.id WHERE im.movement_type = 'Purchase' AND im.moved_at >= CAST('2026-04-01' AS DATE) AND im.moved_at < CAST('2026-05-01' AS DATE) GROUP BY p.name ORDER BY insumo LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "insumo": "Pollo entero de prueba",
    "cantidad": "20.00"
  }
]
```

</details>

<details><summary>TEST-131 — EX=True, VES=1.00</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=1 -->

**Pregunta**

¿Cuántas transformaciones no anuladas hubo en abril de 2026?

**SQL gold**

```sql
SELECT COUNT(*) AS total FROM transformation t WHERE t.annulled = FALSE AND t.date >= DATE '2026-04-01' AND t.date < DATE '2026-05-01' LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "total": 1
  }
]
```

**SQL generada**

```sql
SELECT COUNT(*) AS total_transformaciones FROM public.transformation AS t WHERE t.annulled = FALSE AND t.date >= CAST('2026-04-01' AS DATE) AND t.date < CAST('2026-05-01' AS DATE) LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "total_transformaciones": "1"
  }
]
```

</details>

<details><summary>TEST-132 — EX=True, VES=1.00</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=1 -->

**Pregunta**

¿Qué cantidades de tipo Consumo y Producido hubo en transformaciones no anuladas durante abril de 2026?

**SQL gold**

```sql
SELECT ti.item_type, SUM(ti.quantity) AS cantidad FROM transformation t JOIN transformation_item ti ON ti.transformation_id = t.id WHERE t.annulled = FALSE AND t.date >= DATE '2026-04-01' AND t.date < DATE '2026-05-01' GROUP BY ti.item_type ORDER BY ti.item_type LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "item_type": "Consumo",
    "cantidad": "5.00"
  },
  {
    "item_type": "Producido",
    "cantidad": "2.00"
  }
]
```

**SQL generada**

```sql
SELECT ti.item_type AS tipo, COALESCE(SUM(ti.quantity), 0) AS cantidad FROM public.transformation_item AS ti JOIN public.transformation AS t ON ti.transformation_id = t.id WHERE t.annulled = FALSE AND t.date >= CAST('2026-04-01' AS DATE) AND t.date < CAST('2026-05-01' AS DATE) AND ti.item_type IN ('Consumo', 'Producido') GROUP BY ti.item_type LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "tipo": "Consumo",
    "cantidad": "5.00"
  },
  {
    "tipo": "Producido",
    "cantidad": "2.00"
  }
]
```

</details>

<details><summary>TEST-133 — EX=True, VES=1.00</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=0.99729299999999999 -->

**Pregunta**

¿Qué productos tuvieron ajustes de inventario y en qué cantidad en abril de 2026?

**SQL gold**

```sql
SELECT p.name, SUM(im.quantity) AS cantidad FROM inventory_movement im JOIN product p ON p.id = im.product_id WHERE im.movement_type = 'Adjustment' AND im.moved_at >= DATE '2026-04-01' AND im.moved_at < DATE '2026-05-01' GROUP BY p.id, p.name ORDER BY cantidad DESC LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "name": "Pollo entero de prueba",
    "cantidad": "3.00"
  }
]
```

**SQL generada**

```sql
SELECT p.name AS producto, COALESCE(SUM(im.quantity), 0) AS cantidad_ajustada FROM public.inventory_movement AS im JOIN public.product AS p ON im.product_id = p.id WHERE im.movement_type = 'Adjustment' AND im.moved_at >= CAST('2026-04-01' AS DATE) AND im.moved_at < CAST('2026-05-01' AS DATE) GROUP BY p.name LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "producto": "Pollo entero de prueba",
    "cantidad_ajustada": "3.00"
  }
]
```

</details>

<details><summary>TEST-134 — EX=True, VES=1.00</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=1 -->

**Pregunta**

¿Cuánto sumaron el debe y el haber de los asientos registrados en abril de 2026?

**SQL gold**

```sql
SELECT COALESCE(SUM(jed.debit), 0) AS total_debe, COALESCE(SUM(jed.credit), 0) AS total_haber FROM journal_entry je JOIN journal_entry_detail jed ON jed.entry_id = je.id WHERE je.status = TRUE AND je.entry_date >= DATE '2026-04-01' AND je.entry_date < DATE '2026-05-01' LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "total_debe": "100.00",
    "total_haber": "100.00"
  }
]
```

**SQL generada**

```sql
SELECT COALESCE(SUM(jed.debit), 0) AS total_debe, COALESCE(SUM(jed.credit), 0) AS total_haber FROM public.journal_entry AS je JOIN public.journal_entry_detail AS jed ON jed.entry_id = je.id WHERE (je.entry_date >= CAST('2026-04-01' AS DATE) AND je.entry_date < CAST('2026-05-01' AS DATE)) AND je.status = TRUE LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "total_debe": "100.00",
    "total_haber": "100.00"
  }
]
```

</details>

<details><summary>TEST-135 — EX=True, VES=0.99</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=0.99146100000000004 -->

**Pregunta**

¿Cuál fue el saldo neto por cuenta contable en abril de 2026?

**SQL gold**

```sql
SELECT aa.code, aa.name, SUM(jed.debit) - SUM(jed.credit) AS saldo FROM journal_entry je JOIN journal_entry_detail jed ON jed.entry_id = je.id JOIN accounting_account aa ON aa.id = jed.account_id WHERE je.status = TRUE AND je.entry_date >= DATE '2026-04-01' AND je.entry_date < DATE '2026-05-01' GROUP BY aa.id, aa.code, aa.name ORDER BY aa.code LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "code": "104",
    "name": "Bancos - Cuentas Corrientes",
    "saldo": "-100.00"
  },
  {
    "code": "421",
    "name": "Cuentas por Pagar Comerciales - Terceros",
    "saldo": "100.00"
  }
]
```

**SQL generada**

```sql
SELECT aa.code AS cuenta_codigo, aa.name AS cuenta_nombre, COALESCE(SUM(jed.debit), 0) - COALESCE(SUM(jed.credit), 0) AS saldo_neto FROM public.journal_entry AS je JOIN public.journal_entry_detail AS jed ON jed.entry_id = je.id JOIN public.accounting_account AS aa ON jed.account_id = aa.id WHERE (je.entry_date >= CAST('2026-04-01' AS DATE) AND je.entry_date < CAST('2026-05-01' AS DATE)) AND je.status = TRUE GROUP BY aa.code, aa.name ORDER BY cuenta_codigo LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "cuenta_codigo": "104",
    "cuenta_nombre": "Bancos - Cuentas Corrientes",
    "saldo_neto": "-100.00"
  },
  {
    "cuenta_codigo": "421",
    "cuenta_nombre": "Cuentas por Pagar Comerciales - Terceros",
    "saldo_neto": "100.00"
  }
]
```

</details>

<details><summary>TEST-136 — EX=True, VES=1.00</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=0.99609899999999996 -->

**Pregunta**

¿Cuántos asientos registrados hubo por diario en abril de 2026?

**SQL gold**

```sql
SELECT je.book, COUNT(*) AS total FROM journal_entry je WHERE je.status = TRUE AND je.entry_date >= DATE '2026-04-01' AND je.entry_date < DATE '2026-05-01' GROUP BY je.book ORDER BY total DESC LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "book": "Diario",
    "total": 1
  }
]
```

**SQL generada**

```sql
SELECT je.book AS diario, COUNT(*) AS total_asientos FROM public.journal_entry AS je WHERE (je.entry_date >= CAST('2026-04-01' AS DATE) AND je.entry_date < CAST('2026-05-01' AS DATE)) AND je.status = TRUE GROUP BY je.book LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "diario": "Diario",
    "total_asientos": "1"
  }
]
```

</details>

<details><summary>TEST-137 — EX=True, VES=1.00</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=0.99812299999999998 -->

**Pregunta**

¿Qué asientos registrados no cuadraron entre debe y haber en abril de 2026? Indica el código, la fecha, el total al debe y el total al haber de cada asiento.

**SQL gold**

```sql
SELECT je.code, je.entry_date, SUM(jed.debit) AS total_debe, SUM(jed.credit) AS total_haber FROM journal_entry je JOIN journal_entry_detail jed ON jed.entry_id = je.id WHERE je.status = TRUE AND je.entry_date >= DATE '2026-04-01' AND je.entry_date < DATE '2026-05-01' GROUP BY je.id, je.code, je.entry_date HAVING ABS(SUM(jed.debit) - SUM(jed.credit)) > 0.01 ORDER BY je.entry_date DESC LIMIT 50
```

**Respuesta SQL gold**

```json
[]
```

**SQL generada**

```sql
SELECT je.code AS code, je.entry_date AS entry_date, SUM(jed.debit) AS total_debe, SUM(jed.credit) AS total_haber FROM public.journal_entry AS je JOIN public.journal_entry_detail AS jed ON jed.entry_id = je.id WHERE (je.entry_date >= CAST('2026-04-01' AS DATE) AND je.entry_date < CAST('2026-05-01' AS DATE)) AND je.status = TRUE GROUP BY je.id, je.code, je.entry_date HAVING ABS(SUM(jed.debit) - SUM(jed.credit)) > 0.01 LIMIT 50
```

**Respuesta SQL generada**

```json
[]
```

</details>

<details><summary>TEST-138 — EX=True, VES=1.00</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=1 -->

**Pregunta**

¿Cuál fue el saldo neto del elemento contable 4 en abril de 2026?

**SQL gold**

```sql
SELECT COALESCE(SUM(jed.debit), 0) - COALESCE(SUM(jed.credit), 0) AS saldo FROM journal_entry je JOIN journal_entry_detail jed ON jed.entry_id = je.id JOIN accounting_account aa ON aa.id = jed.account_id WHERE je.status = TRUE AND aa.code LIKE '4%' AND je.entry_date >= DATE '2026-04-01' AND je.entry_date < DATE '2026-05-01' LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "saldo": "100.00"
  }
]
```

**SQL generada**

```sql
SELECT COALESCE(SUM(jed.debit), 0) - COALESCE(SUM(jed.credit), 0) AS saldo_neto FROM public.journal_entry_detail AS jed JOIN public.journal_entry AS je ON jed.entry_id = je.id JOIN public.accounting_account AS aa ON jed.account_id = aa.id WHERE (aa.code LIKE '4%' AND je.entry_date >= CAST('2026-04-01' AS DATE) AND je.entry_date < CAST('2026-05-01' AS DATE)) AND je.status = TRUE LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "saldo_neto": "100.00"
  }
]
```

</details>

<details><summary>TEST-139 — EX=True, VES=1.00</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=1 -->

**Pregunta**

¿Cuánto sumaron el debe y el haber por tipo de cuenta en abril de 2026?

**SQL gold**

```sql
SELECT aa.type, SUM(jed.debit) AS total_debe, SUM(jed.credit) AS total_haber FROM journal_entry je JOIN journal_entry_detail jed ON jed.entry_id = je.id JOIN accounting_account aa ON aa.id = jed.account_id WHERE je.status = TRUE AND je.entry_date >= DATE '2026-04-01' AND je.entry_date < DATE '2026-05-01' GROUP BY aa.type ORDER BY aa.type LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "type": "Activo",
    "total_debe": "0.00",
    "total_haber": "100.00"
  },
  {
    "type": "Pasivo",
    "total_debe": "100.00",
    "total_haber": "0.00"
  }
]
```

**SQL generada**

```sql
SELECT aa.type AS tipo_cuenta, COALESCE(SUM(jed.debit), 0) AS total_debe, COALESCE(SUM(jed.credit), 0) AS total_haber FROM public.journal_entry_detail AS jed JOIN public.journal_entry AS je ON jed.entry_id = je.id JOIN public.accounting_account AS aa ON jed.account_id = aa.id WHERE (je.entry_date >= CAST('2026-04-01' AS DATE) AND je.entry_date < CAST('2026-05-01' AS DATE)) AND je.status = TRUE GROUP BY aa.type LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "tipo_cuenta": "Activo",
    "total_debe": "0.00",
    "total_haber": "100.00"
  },
  {
    "tipo_cuenta": "Pasivo",
    "total_debe": "100.00",
    "total_haber": "0.00"
  }
]
```

</details>

<details><summary>TEST-140 — EX=True, VES=1.00</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=1 -->

**Pregunta**

¿Cuántos periodos contables con estado abierto estuvieron vigentes en algún momento de abril de 2026?

**SQL gold**

```sql
SELECT COUNT(*) AS total FROM accounting_period ap WHERE ap.status = 'OPEN' AND ap.start_date < DATE '2026-05-01' AND ap.end_date >= DATE '2026-04-01' LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "total": 1
  }
]
```

**SQL generada**

```sql
SELECT COUNT(*) AS periodos_abiertos FROM public.accounting_period AS ap WHERE ap.status = 'OPEN' AND ap.start_date < CAST('2026-05-01' AS DATE) AND ap.end_date >= CAST('2026-04-01' AS DATE) LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "periodos_abiertos": "1"
  }
]
```

</details>

<details><summary>TEST-141 — EX=True, VES=1.00</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=1 -->

**Pregunta**

¿Cuál fue el importe total de los comprobantes emitidos en mayo de 2026?

**SQL gold**

```sql
SELECT COALESCE(SUM(si.total_amount), 0) AS total FROM sales_invoice si WHERE si.status = 'Issued' AND si.issued_at >= DATE '2026-05-01' AND si.issued_at < DATE '2026-06-01' LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "total": "165.00"
  }
]
```

**SQL generada**

```sql
SELECT COALESCE(SUM(si.total_amount), 0) AS total_importe FROM public.sales_invoice AS si WHERE si.issued_at >= CAST('2026-05-01' AS DATE) AND si.issued_at < CAST('2026-06-01' AS DATE) LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "total_importe": "165.00"
  }
]
```

</details>

<details><summary>TEST-142 — EX=True, VES=0.98</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=0.98025099999999998 -->

**Pregunta**

¿Cuánto se facturó por cada tipo de comprobante en mayo de 2026?

**SQL gold**

```sql
SELECT si.voucher_type, SUM(si.total_amount) AS total FROM sales_invoice si WHERE si.status = 'Issued' AND si.issued_at >= DATE '2026-05-01' AND si.issued_at < DATE '2026-06-01' GROUP BY si.voucher_type ORDER BY total DESC LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "voucher_type": "Boleta",
    "total": "110.00"
  },
  {
    "voucher_type": "Factura",
    "total": "55.00"
  }
]
```

**SQL generada**

```sql
SELECT si.voucher_type AS tipo_comprobante, SUM(si.total_amount) AS total_facturado FROM public.sales_invoice AS si WHERE si.issued_at >= CAST('2026-05-01' AS DATE) AND si.issued_at < CAST('2026-06-01' AS DATE) GROUP BY si.voucher_type LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "tipo_comprobante": "Boleta",
    "total_facturado": "110.00"
  },
  {
    "tipo_comprobante": "Factura",
    "total_facturado": "55.00"
  }
]
```

</details>

<details><summary>TEST-143 — EX=True, VES=1.00</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=1 -->

**Pregunta**

¿Cuánto se cobró por cada medio de pago en mayo de 2026?

**SQL gold**

```sql
SELECT pt.name AS medio, SUM(sp.amount) AS total FROM sales_payment sp JOIN payment_type pt ON pt.id = sp.payment_type_id WHERE sp.paid_at >= DATE '2026-05-01' AND sp.paid_at < DATE '2026-06-01' GROUP BY pt.id, pt.name ORDER BY total DESC LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "medio": "Tarjeta",
    "total": "95.00"
  },
  {
    "medio": "Efectivo",
    "total": "70.00"
  }
]
```

**SQL generada**

```sql
SELECT pt.name AS medio_pago, COALESCE(SUM(sp.amount), 0) AS total_cobrado FROM public.sales_payment AS sp JOIN public.payment_type AS pt ON sp.payment_type_id = pt.id WHERE sp.paid_at >= CAST('2026-05-01 00:00:00' AS TIMESTAMP) AND sp.paid_at < CAST('2026-06-01 00:00:00' AS TIMESTAMP) GROUP BY pt.name ORDER BY total_cobrado DESC LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "medio_pago": "Tarjeta",
    "total_cobrado": "95.00"
  },
  {
    "medio_pago": "Efectivo",
    "total_cobrado": "70.00"
  }
]
```

</details>

<details><summary>TEST-144 — EX=True, VES=1.00</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=0.99618899999999999 -->

**Pregunta**

¿Cuántos pedidos cerrados para llevar hubo en mayo de 2026?

**SQL gold**

```sql
SELECT COUNT(*) AS total FROM sales_order so WHERE so.order_type = 'Llevar' AND so.status = 'Closed' AND so.ordered_at >= DATE '2026-05-01' AND so.ordered_at < DATE '2026-06-01' LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "total": 1
  }
]
```

**SQL generada**

```sql
SELECT COUNT(*) AS total_pedidos FROM public.sales_order AS so WHERE so.order_type = 'Llevar' AND so.status = 'Closed' AND so.ordered_at >= CAST('2026-05-01 00:00:00' AS TIMESTAMP) AND so.ordered_at < CAST('2026-06-01 00:00:00' AS TIMESTAMP) LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "total_pedidos": "1"
  }
]
```

</details>

<details><summary>TEST-145 — EX=True, VES=1.00</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=1 -->

**Pregunta**

¿Qué productos vendieron más unidades en pedidos cerrados durante mayo de 2026?

**SQL gold**

```sql
SELECT p.name, SUM(oi.quantity) AS unidades FROM sales_order so JOIN order_item oi ON oi.order_id = so.id JOIN product p ON p.id = oi.product_id WHERE so.status = 'Closed' AND p.sellable = TRUE AND so.ordered_at >= DATE '2026-05-01' AND so.ordered_at < DATE '2026-06-01' GROUP BY p.id, p.name ORDER BY unidades DESC LIMIT 5
```

**Respuesta SQL gold**

```json
[
  {
    "name": "Pollo a la brasa de prueba",
    "unidades": 3
  }
]
```

**SQL generada**

```sql
SELECT p.name AS producto, SUM(oi.quantity) AS unidades_vendidas FROM public.sales_order AS so JOIN public.order_item AS oi ON oi.order_id = so.id JOIN public.product AS p ON p.id = oi.product_id WHERE so.status = 'Closed' AND so.ordered_at >= CAST('2026-05-01' AS DATE) AND so.ordered_at < CAST('2026-06-01' AS DATE) GROUP BY p.name ORDER BY unidades_vendidas DESC LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "producto": "Pollo a la brasa de prueba",
    "unidades_vendidas": "3"
  }
]
```

</details>

<details><summary>TEST-146 — EX=True, VES=1.00</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=1 -->

**Pregunta**

¿Cuál fue el total vendido por canal de pedido en mayo de 2026?

**SQL gold**

```sql
SELECT so.order_type, SUM(oi.subtotal) AS total FROM sales_order so JOIN order_item oi ON oi.order_id = so.id WHERE so.status = 'Closed' AND so.ordered_at >= DATE '2026-05-01' AND so.ordered_at < DATE '2026-06-01' GROUP BY so.order_type ORDER BY total DESC LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "order_type": "Mesa",
    "total": "110.00"
  },
  {
    "order_type": "Llevar",
    "total": "55.00"
  }
]
```

**SQL generada**

```sql
SELECT so.order_type AS canal, COALESCE(SUM(si.total_amount), 0) AS total_vendido FROM public.sales_invoice AS si JOIN public.sales_order AS so ON si.order_id = so.id WHERE si.issued_at >= CAST('2026-05-01' AS DATE) AND si.issued_at < CAST('2026-06-01' AS DATE) GROUP BY so.order_type LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "canal": "Llevar",
    "total_vendido": "55.00"
  },
  {
    "canal": "Mesa",
    "total_vendido": "110.00"
  }
]
```

</details>

<details><summary>TEST-147 — EX=True, VES=1.00</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=1 -->

**Pregunta**

¿Cuántos pedidos cerrados se atendieron en cada mesa durante mayo de 2026?

**SQL gold**

```sql
SELECT dt.number AS mesa, COUNT(DISTINCT so.id) AS pedidos FROM sales_order so JOIN order_table ot ON ot.order_id = so.id JOIN dining_table dt ON dt.id = ot.table_id WHERE so.status = 'Closed' AND so.order_type = 'Mesa' AND so.ordered_at >= DATE '2026-05-01' AND so.ordered_at < DATE '2026-06-01' GROUP BY dt.id, dt.number ORDER BY dt.number LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "mesa": 99,
    "pedidos": 1
  }
]
```

**SQL generada**

```sql
SELECT dt.number AS mesa, COUNT(*) AS pedidos_cerrados FROM public.sales_order AS so JOIN public.order_table AS ot ON ot.order_id = so.id JOIN public.dining_table AS dt ON dt.id = ot.table_id WHERE so.status = 'Closed' AND so.ordered_at >= CAST('2026-05-01' AS DATE) AND so.ordered_at < CAST('2026-06-01' AS DATE) GROUP BY dt.number ORDER BY mesa LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "mesa": "99",
    "pedidos_cerrados": "1"
  }
]
```

</details>

<details><summary>TEST-148 — EX=False, VES=0.00</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=false ves=0 -->

**Pregunta**

¿Cuál fue el total de facturas de compra activas en mayo de 2026?

**SQL gold**

```sql
SELECT COALESCE(SUM(pi.total_amount), 0) AS total FROM purchase_invoice pi WHERE pi.active = TRUE AND pi.issued_at >= DATE '2026-05-01' AND pi.issued_at < DATE '2026-06-01' LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "total": "236.00"
  }
]
```

**SQL generada**

```sql
SELECT COUNT(*) AS total_facturas FROM public.purchase_invoice AS pi WHERE pi.active = TRUE AND pi.issued_at >= CAST('2026-05-01' AS DATE) AND pi.issued_at < CAST('2026-06-01' AS DATE) LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "total_facturas": "1"
  }
]
```

</details>

<details><summary>TEST-149 — EX=True, VES=0.99</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=0.98728400000000005 -->

**Pregunta**

¿Cuánto se compró a cada proveedor en mayo de 2026?

**SQL gold**

```sql
SELECT s.business_name AS proveedor, SUM(pi.total_amount) AS total FROM purchase_invoice pi JOIN supplier s ON s.id = pi.supplier_id WHERE pi.active = TRUE AND pi.issued_at >= DATE '2026-05-01' AND pi.issued_at < DATE '2026-06-01' GROUP BY s.id, s.business_name ORDER BY total DESC LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "proveedor": "Avícola Buen Sabor de Prueba",
    "total": "236.00"
  }
]
```

**SQL generada**

```sql
SELECT s.business_name AS proveedor, COALESCE(SUM(pi.total_amount), 0) AS total_comprado FROM public.purchase_invoice AS pi JOIN public.supplier AS s ON pi.supplier_id = s.id WHERE pi.issued_at >= CAST('2026-05-01' AS DATE) AND pi.issued_at < CAST('2026-06-01' AS DATE) GROUP BY s.business_name ORDER BY total_comprado DESC LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "proveedor": "Avícola Buen Sabor de Prueba",
    "total_comprado": "236.00"
  }
]
```

</details>

<details><summary>TEST-150 — EX=True, VES=0.99</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=0.98679099999999997 -->

**Pregunta**

¿Cuánto se pagó por cada medio de pago a proveedores en mayo de 2026?

**SQL gold**

```sql
SELECT pt.name AS medio, SUM(pp.amount) AS total FROM purchase_payment pp JOIN payment_type pt ON pt.id = pp.payment_type_id WHERE pp.paid_at >= DATE '2026-05-01' AND pp.paid_at < DATE '2026-06-01' GROUP BY pt.id, pt.name ORDER BY total DESC LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "medio": "Efectivo",
    "total": "100.00"
  }
]
```

**SQL generada**

```sql
SELECT pt.name AS medio_pago, COALESCE(SUM(pp.amount), 0) AS total_pagado FROM public.purchase_payment AS pp JOIN public.purchase_invoice AS pi ON pp.purchase_invoice_id = pi.id JOIN public.payment_type AS pt ON pp.payment_type_id = pt.id WHERE pp.paid_at >= CAST('2026-05-01' AS DATE) AND pp.paid_at < CAST('2026-06-01' AS DATE) GROUP BY pt.name LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "medio_pago": "Efectivo",
    "total_pagado": "100.00"
  }
]
```

</details>

<details><summary>TEST-151 — EX=True, VES=0.98</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=0.98437799999999998 -->

**Pregunta**

¿Cuánto se gastó por categoría en compras informales durante mayo de 2026?

**SQL gold**

```sql
SELECT ip.expense_category, SUM(ip.amount_paid) AS total FROM informal_purchase ip WHERE ip.annulled = FALSE AND ip.date >= DATE '2026-05-01' AND ip.date < DATE '2026-06-01' GROUP BY ip.expense_category ORDER BY total DESC LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "expense_category": "CleaningSupplies",
    "total": "38.00"
  }
]
```

**SQL generada**

```sql
SELECT ip.expense_category AS expense_category, COALESCE(SUM(ip.amount_paid), 0) AS total_gasto FROM public.informal_purchase AS ip WHERE ip.date >= CAST('2026-05-01' AS DATE) AND ip.date < CAST('2026-06-01' AS DATE) AND ip.annulled = FALSE GROUP BY ip.expense_category LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "expense_category": "CleaningSupplies",
    "total_gasto": "38.00"
  }
]
```

</details>

<details><summary>TEST-152 — EX=True, VES=1.00</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=1 -->

**Pregunta**

¿Cuántas órdenes de compra hubo por estado en mayo de 2026?

**SQL gold**

```sql
SELECT po.status, COUNT(*) AS total FROM purchase_order po WHERE po.issued_at >= DATE '2026-05-01' AND po.issued_at < DATE '2026-06-01' GROUP BY po.status ORDER BY total DESC LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "status": "Pending",
    "total": 1
  },
  {
    "status": "FullyReceived",
    "total": 1
  }
]
```

**SQL generada**

```sql
SELECT po.status AS estado, COUNT(*) AS total_ordenes FROM public.purchase_order AS po WHERE po.issued_at >= CAST('2026-05-01' AS DATE) AND po.issued_at < CAST('2026-06-01' AS DATE) GROUP BY po.status LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "estado": "Pending",
    "total_ordenes": "1"
  },
  {
    "estado": "FullyReceived",
    "total_ordenes": "1"
  }
]
```

</details>

<details><summary>TEST-153 — EX=True, VES=0.99</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=0.994421 -->

**Pregunta**

¿Cuántas unidades recibidas hubo por producto en órdenes de compra de mayo de 2026?

**SQL gold**

```sql
SELECT p.name, SUM(poi.quantity_received) AS unidades FROM purchase_order po JOIN purchase_order_item poi ON poi.purchase_order_id = po.id JOIN product p ON p.id = poi.product_id WHERE po.issued_at >= DATE '2026-05-01' AND po.issued_at < DATE '2026-06-01' GROUP BY p.id, p.name ORDER BY unidades DESC LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "name": "Pollo entero de prueba",
    "unidades": "20.00"
  }
]
```

**SQL generada**

```sql
SELECT p.id AS product_id, p.name AS product_name, COALESCE(SUM(poi.quantity_received), 0) AS total_received FROM public.purchase_order AS po JOIN public.purchase_order_item AS poi ON poi.purchase_order_id = po.id JOIN public.product AS p ON p.id = poi.product_id WHERE po.issued_at >= CAST('2026-05-01' AS DATE) AND po.issued_at < CAST('2026-06-01' AS DATE) GROUP BY p.id, p.name LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "product_id": "21",
    "product_name": "Pollo entero de prueba",
    "total_received": "20.00"
  }
]
```

</details>

<details><summary>TEST-154 — EX=False, VES=0.00</summary>

<!-- sql-agent-case exact=false succeeded=false accuracy=false ves=0 -->

**Pregunta**

¿Qué facturas de compra activas tienen saldo pendiente en mayo de 2026? Indica el proveedor, la serie, el número y el saldo pendiente de cada factura.

**SQL gold**

```sql
SELECT s.business_name AS proveedor, pi.series, pi.number, pi.total_amount - COALESCE(SUM(pp.amount), 0) AS saldo_pendiente FROM purchase_invoice pi JOIN supplier s ON s.id = pi.supplier_id LEFT JOIN purchase_payment pp ON pp.purchase_invoice_id = pi.id WHERE pi.active = TRUE AND pi.issued_at >= DATE '2026-05-01' AND pi.issued_at < DATE '2026-06-01' GROUP BY s.id, s.business_name, pi.id, pi.series, pi.number, pi.total_amount HAVING pi.total_amount - COALESCE(SUM(pp.amount), 0) > 0 ORDER BY saldo_pendiente DESC LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "proveedor": "Avícola Buen Sabor de Prueba",
    "series": "F026",
    "number": 990005,
    "saldo_pendiente": "136.00"
  }
]
```

**SQL generada**

```sql
[SIN SQL]
```

**Respuesta SQL generada**

```json
[NO EJECUTADA]
```

</details>

<details><summary>TEST-155 — EX=True, VES=0.98</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=0.98062899999999997 -->

**Pregunta**

¿Cuál fue el total de egresos de caja en mayo de 2026?

**SQL gold**

```sql
SELECT COALESCE(SUM(cm.amount), 0) AS total FROM cash_movement cm WHERE cm.type = 'EXPENSE' AND cm.created_at >= DATE '2026-05-01' AND cm.created_at < DATE '2026-06-01' LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "total": "45.00"
  }
]
```

**SQL generada**

```sql
SELECT COALESCE(SUM(cm.amount), 0) AS total_egresos FROM public.cash_movement AS cm JOIN public.cash_session AS cs ON cm.session_id = cs.id WHERE cm.type = 'EXPENSE' AND cm.created_at >= CAST('2026-05-01' AS DATE) AND cm.created_at < CAST('2026-06-01' AS DATE) LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "total_egresos": "45.00"
  }
]
```

</details>

<details><summary>TEST-156 — EX=False, VES=0.00</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=false ves=0 -->

**Pregunta**

¿Cuál fue el total de ingresos registrados en caja en mayo de 2026?

**SQL gold**

```sql
SELECT COALESCE(SUM(cm.amount), 0) AS total FROM cash_movement cm WHERE cm.type = 'INCOME' AND cm.created_at >= DATE '2026-05-01' AND cm.created_at < DATE '2026-06-01' LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "total": "120.00"
  }
]
```

**SQL generada**

```sql
SELECT COALESCE(SUM(cs.sales_cash), 0) AS total_ingresos_caja FROM public.cash_session AS cs WHERE cs.closed_at >= CAST('2026-05-01' AS DATE) AND cs.closed_at < CAST('2026-06-01' AS DATE) LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "total_ingresos_caja": "850.00"
  }
]
```

</details>

<details><summary>TEST-157 — EX=True, VES=1.00</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=0.99822100000000002 -->

**Pregunta**

¿Cuántas sesiones cerradas tuvo cada caja durante mayo de 2026?

**SQL gold**

```sql
SELECT cr.name AS caja, COUNT(*) AS sesiones FROM cash_session cs JOIN cash_register cr ON cr.id = cs.cash_register_id WHERE cs.status = 'CLOSED' AND cs.closed_at >= DATE '2026-05-01' AND cs.closed_at < DATE '2026-06-01' GROUP BY cr.id, cr.name ORDER BY sesiones DESC LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "caja": "Caja de Prueba",
    "sesiones": 1
  }
]
```

**SQL generada**

```sql
SELECT cr.name AS caja, COUNT(cs.id) AS sesiones_cerradas FROM public.cash_session AS cs JOIN public.cash_register AS cr ON cs.cash_register_id = cr.id WHERE cs.status = 'CLOSED' AND cs.closed_at >= CAST('2026-05-01' AS DATE) AND cs.closed_at < CAST('2026-06-01' AS DATE) GROUP BY cr.name ORDER BY caja LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "caja": "Caja de Prueba",
    "sesiones_cerradas": "1"
  }
]
```

</details>

<details><summary>TEST-158 — EX=True, VES=1.00</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=1 -->

**Pregunta**

¿Cuánto se registró en ventas en efectivo y otros medios, desglosado por caja, en las sesiones cerradas durante mayo de 2026?

**SQL gold**

```sql
SELECT cr.name AS caja, SUM(cs.sales_cash) AS ventas_efectivo, SUM(cs.sales_other) AS ventas_otros FROM cash_session cs JOIN cash_register cr ON cr.id = cs.cash_register_id WHERE cs.status = 'CLOSED' AND cs.closed_at >= DATE '2026-05-01' AND cs.closed_at < DATE '2026-06-01' GROUP BY cr.id, cr.name ORDER BY caja LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "caja": "Caja de Prueba",
    "ventas_efectivo": "850.00",
    "ventas_otros": "420.00"
  }
]
```

**SQL generada**

```sql
SELECT cr.name AS caja, COALESCE(SUM(cs.sales_cash), 0) AS total_efectivo, COALESCE(SUM(cs.sales_other), 0) AS total_otros FROM public.cash_session AS cs JOIN public.cash_register AS cr ON cs.cash_register_id = cr.id WHERE cs.status = 'CLOSED' AND cs.closed_at >= CAST('2026-05-01' AS DATE) AND cs.closed_at < CAST('2026-06-01' AS DATE) GROUP BY cr.name ORDER BY caja LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "caja": "Caja de Prueba",
    "total_efectivo": "850.00",
    "total_otros": "420.00"
  }
]
```

</details>

<details><summary>TEST-159 — EX=True, VES=0.93</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=0.934396 -->

**Pregunta**

¿Cuál fue la suma de las diferencias de cierre de las sesiones cerradas en mayo de 2026?

**SQL gold**

```sql
SELECT COALESCE(SUM(cs.difference), 0) AS diferencia FROM cash_session cs WHERE cs.status = 'CLOSED' AND cs.closed_at >= DATE '2026-05-01' AND cs.closed_at < DATE '2026-06-01' LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "diferencia": "-5.00"
  }
]
```

**SQL generada**

```sql
SELECT COALESCE(SUM(cs.difference), 0) AS suma_diferencias FROM public.cash_session AS cs WHERE cs.status = 'CLOSED' AND cs.closed_at >= CAST('2026-05-01' AS DATE) AND cs.closed_at < CAST('2026-06-01' AS DATE) LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "suma_diferencias": "-5.00"
  }
]
```

</details>

<details><summary>TEST-160 — EX=True, VES=1.00</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=0.99819500000000005 -->

**Pregunta**

¿Cuánto dinero se movió por tipo de movimiento de caja en mayo de 2026?

**SQL gold**

```sql
SELECT cm.type, SUM(cm.amount) AS total FROM cash_movement cm WHERE cm.created_at >= DATE '2026-05-01' AND cm.created_at < DATE '2026-06-01' GROUP BY cm.type ORDER BY total DESC LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "type": "INCOME",
    "total": "120.00"
  },
  {
    "type": "EXPENSE",
    "total": "45.00"
  }
]
```

**SQL generada**

```sql
SELECT cm.type AS tipo_movimiento, COALESCE(SUM(cm.amount), 0) AS total_movido FROM public.cash_movement AS cm JOIN public.cash_session AS cs ON cm.session_id = cs.id WHERE cm.created_at >= CAST('2026-05-01' AS DATE) AND cm.created_at < CAST('2026-06-01' AS DATE) GROUP BY cm.type LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "tipo_movimiento": "INCOME",
    "total_movido": "120.00"
  },
  {
    "tipo_movimiento": "EXPENSE",
    "total_movido": "45.00"
  }
]
```

</details>

<details><summary>TEST-161 — EX=True, VES=1.00</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=1 -->

**Pregunta**

¿Cuál fue el importe de los egresos manuales de caja, desglosado por caja registradora, en mayo de 2026?

**SQL gold**

```sql
SELECT cr.name AS caja, SUM(cm.amount) AS egresos FROM cash_movement cm JOIN cash_session cs ON cs.id = cm.session_id JOIN cash_register cr ON cr.id = cs.cash_register_id WHERE cm.type = 'EXPENSE' AND cm.created_at >= DATE '2026-05-01' AND cm.created_at < DATE '2026-06-01' GROUP BY cr.id, cr.name ORDER BY egresos DESC LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "caja": "Caja de Prueba",
    "egresos": "45.00"
  }
]
```

**SQL generada**

```sql
SELECT cr.name AS caja_registradora, COALESCE(SUM(cm.amount), 0) AS total_egresos FROM public.cash_movement AS cm JOIN public.cash_session AS cs ON cm.session_id = cs.id JOIN public.cash_register AS cr ON cs.cash_register_id = cr.id WHERE cm.type = 'EXPENSE' AND cm.created_at >= CAST('2026-05-01' AS DATE) AND cm.created_at < CAST('2026-06-01' AS DATE) GROUP BY cr.name LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "caja_registradora": "Caja de Prueba",
    "total_egresos": "45.00"
  }
]
```

</details>

<details><summary>TEST-162 — EX=True, VES=0.95</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=0.95158699999999996 -->

**Pregunta**

¿Cuántos movimientos y qué cantidad hubo por tipo de movimiento de inventario en mayo de 2026?

**SQL gold**

```sql
SELECT im.movement_type, COUNT(*) AS movimientos, SUM(im.quantity) AS cantidad FROM inventory_movement im WHERE im.moved_at >= DATE '2026-05-01' AND im.moved_at < DATE '2026-06-01' GROUP BY im.movement_type ORDER BY movimientos DESC LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "movement_type": "Purchase",
    "movimientos": 1,
    "cantidad": "20.00"
  },
  {
    "movement_type": "Sale",
    "movimientos": 1,
    "cantidad": "2.00"
  },
  {
    "movement_type": "Shrinkage",
    "movimientos": 1,
    "cantidad": "1.00"
  },
  {
    "movement_type": "Adjustment",
    "movimientos": 1,
    "cantidad": "3.00"
  }
]
```

**SQL generada**

```sql
SELECT im.movement_type AS tipo_movimiento, COUNT(*) AS cantidad_movimientos, COALESCE(SUM(im.quantity), 0) AS total_cantidad FROM public.inventory_movement AS im WHERE im.moved_at >= CAST('2026-05-01' AS DATE) AND im.moved_at < CAST('2026-06-01' AS DATE) GROUP BY im.movement_type LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "tipo_movimiento": "Purchase",
    "cantidad_movimientos": "1",
    "total_cantidad": "20.00"
  },
  {
    "tipo_movimiento": "Sale",
    "cantidad_movimientos": "1",
    "total_cantidad": "2.00"
  },
  {
    "tipo_movimiento": "Shrinkage",
    "cantidad_movimientos": "1",
    "total_cantidad": "1.00"
  },
  {
    "tipo_movimiento": "Adjustment",
    "cantidad_movimientos": "1",
    "total_cantidad": "3.00"
  }
]
```

</details>

<details><summary>TEST-163 — EX=True, VES=0.98</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=0.98371900000000001 -->

**Pregunta**

¿Qué productos tuvieron salidas por venta y cuántas unidades en mayo de 2026?

**SQL gold**

```sql
SELECT p.name, SUM(im.quantity) AS cantidad FROM inventory_movement im JOIN product p ON p.id = im.product_id WHERE im.movement_type = 'Sale' AND im.moved_at >= DATE '2026-05-01' AND im.moved_at < DATE '2026-06-01' GROUP BY p.id, p.name ORDER BY cantidad DESC LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "name": "Pollo a la brasa de prueba",
    "cantidad": "2.00"
  }
]
```

**SQL generada**

```sql
SELECT p.id AS product_id, p.name AS product_name, COALESCE(SUM(im.quantity), 0) AS total_units_sold FROM public.inventory_movement AS im JOIN public.product AS p ON im.product_id = p.id WHERE im.movement_type = 'Sale' AND im.moved_at >= CAST('2026-05-01' AS DATE) AND im.moved_at < CAST('2026-06-01' AS DATE) GROUP BY p.id, p.name ORDER BY total_units_sold DESC LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "product_id": "22",
    "product_name": "Pollo a la brasa de prueba",
    "total_units_sold": "2.00"
  }
]
```

</details>

<details><summary>TEST-164 — EX=True, VES=1.00</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=1 -->

**Pregunta**

¿Qué productos tuvieron mermas y qué cantidad en mayo de 2026?

**SQL gold**

```sql
SELECT p.name, SUM(im.quantity) AS cantidad FROM inventory_movement im JOIN product p ON p.id = im.product_id WHERE im.movement_type = 'Shrinkage' AND im.moved_at >= DATE '2026-05-01' AND im.moved_at < DATE '2026-06-01' GROUP BY p.id, p.name ORDER BY cantidad DESC LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "name": "Pollo entero de prueba",
    "cantidad": "1.00"
  }
]
```

**SQL generada**

```sql
SELECT p.name AS producto, COALESCE(SUM(im.quantity), 0) AS cantidad FROM public.inventory_movement AS im JOIN public.product AS p ON im.product_id = p.id WHERE im.movement_type = 'Shrinkage' AND im.moved_at >= CAST('2026-05-01' AS DATE) AND im.moved_at < CAST('2026-06-01' AS DATE) GROUP BY p.name LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "producto": "Pollo entero de prueba",
    "cantidad": "1.00"
  }
]
```

</details>

<details><summary>TEST-165 — EX=True, VES=1.00</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=1 -->

**Pregunta**

¿Qué insumos ingresaron por compras y en qué cantidad durante mayo de 2026?

**SQL gold**

```sql
SELECT p.name, SUM(im.quantity) AS cantidad FROM inventory_movement im JOIN product p ON p.id = im.product_id WHERE im.movement_type = 'Purchase' AND im.moved_at >= DATE '2026-05-01' AND im.moved_at < DATE '2026-06-01' GROUP BY p.id, p.name ORDER BY cantidad DESC LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "name": "Pollo entero de prueba",
    "cantidad": "20.00"
  }
]
```

**SQL generada**

```sql
SELECT p.name AS producto, COALESCE(SUM(im.quantity), 0) AS cantidad_ingresada FROM public.inventory_movement AS im JOIN public.product AS p ON im.product_id = p.id WHERE im.movement_type = 'Purchase' AND im.moved_at >= CAST('2026-05-01' AS DATE) AND im.moved_at < CAST('2026-06-01' AS DATE) GROUP BY p.name ORDER BY producto LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "producto": "Pollo entero de prueba",
    "cantidad_ingresada": "20.00"
  }
]
```

</details>

<details><summary>TEST-166 — EX=True, VES=1.00</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=0.99824299999999999 -->

**Pregunta**

¿Cuántas transformaciones no anuladas hubo en mayo de 2026?

**SQL gold**

```sql
SELECT COUNT(*) AS total FROM transformation t WHERE t.annulled = FALSE AND t.date >= DATE '2026-05-01' AND t.date < DATE '2026-06-01' LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "total": 1
  }
]
```

**SQL generada**

```sql
SELECT COUNT(*) AS total_transformaciones FROM public.transformation AS t WHERE t.annulled = FALSE AND t.date >= CAST('2026-05-01' AS DATE) AND t.date < CAST('2026-06-01' AS DATE) LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "total_transformaciones": "1"
  }
]
```

</details>

<details><summary>TEST-167 — EX=True, VES=1.00</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=1 -->

**Pregunta**

¿Qué cantidades de tipo Consumo y Producido hubo en transformaciones no anuladas durante mayo de 2026?

**SQL gold**

```sql
SELECT ti.item_type, SUM(ti.quantity) AS cantidad FROM transformation t JOIN transformation_item ti ON ti.transformation_id = t.id WHERE t.annulled = FALSE AND t.date >= DATE '2026-05-01' AND t.date < DATE '2026-06-01' GROUP BY ti.item_type ORDER BY ti.item_type LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "item_type": "Consumo",
    "cantidad": "5.00"
  },
  {
    "item_type": "Producido",
    "cantidad": "2.00"
  }
]
```

**SQL generada**

```sql
SELECT ti.item_type AS tipo, COALESCE(SUM(ti.quantity), 0) AS cantidad FROM public.transformation_item AS ti JOIN public.transformation AS t ON ti.transformation_id = t.id WHERE t.annulled = FALSE AND t.date >= CAST('2026-05-01' AS DATE) AND t.date < CAST('2026-06-01' AS DATE) AND ti.item_type IN ('Consumo', 'Producido') GROUP BY ti.item_type LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "tipo": "Consumo",
    "cantidad": "5.00"
  },
  {
    "tipo": "Producido",
    "cantidad": "2.00"
  }
]
```

</details>

<details><summary>TEST-168 — EX=True, VES=0.99</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=0.99124999999999996 -->

**Pregunta**

¿Qué productos tuvieron ajustes de inventario y en qué cantidad en mayo de 2026?

**SQL gold**

```sql
SELECT p.name, SUM(im.quantity) AS cantidad FROM inventory_movement im JOIN product p ON p.id = im.product_id WHERE im.movement_type = 'Adjustment' AND im.moved_at >= DATE '2026-05-01' AND im.moved_at < DATE '2026-06-01' GROUP BY p.id, p.name ORDER BY cantidad DESC LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "name": "Pollo entero de prueba",
    "cantidad": "3.00"
  }
]
```

**SQL generada**

```sql
SELECT p.name AS producto, im.quantity AS cantidad FROM public.inventory_movement AS im JOIN public.product AS p ON im.product_id = p.id WHERE im.movement_type = 'Adjustment' AND im.moved_at >= CAST('2026-05-01' AS DATE) AND im.moved_at < CAST('2026-06-01' AS DATE) LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "producto": "Pollo entero de prueba",
    "cantidad": "3.00"
  }
]
```

</details>

<details><summary>TEST-169 — EX=True, VES=0.99</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=0.991865 -->

**Pregunta**

¿Cuánto sumaron el debe y el haber de los asientos registrados en mayo de 2026?

**SQL gold**

```sql
SELECT COALESCE(SUM(jed.debit), 0) AS total_debe, COALESCE(SUM(jed.credit), 0) AS total_haber FROM journal_entry je JOIN journal_entry_detail jed ON jed.entry_id = je.id WHERE je.status = TRUE AND je.entry_date >= DATE '2026-05-01' AND je.entry_date < DATE '2026-06-01' LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "total_debe": "100.00",
    "total_haber": "100.00"
  }
]
```

**SQL generada**

```sql
SELECT SUM(jed.debit) AS total_debe, SUM(jed.credit) AS total_haber FROM public.journal_entry AS je JOIN public.journal_entry_detail AS jed ON jed.entry_id = je.id WHERE (je.entry_date >= CAST('2026-05-01' AS DATE) AND je.entry_date < CAST('2026-06-01' AS DATE)) AND je.status = TRUE LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "total_debe": "100.00",
    "total_haber": "100.00"
  }
]
```

</details>

<details><summary>TEST-170 — EX=True, VES=1.00</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=0.99773100000000003 -->

**Pregunta**

¿Cuál fue el saldo neto por cuenta contable en mayo de 2026?

**SQL gold**

```sql
SELECT aa.code, aa.name, SUM(jed.debit) - SUM(jed.credit) AS saldo FROM journal_entry je JOIN journal_entry_detail jed ON jed.entry_id = je.id JOIN accounting_account aa ON aa.id = jed.account_id WHERE je.status = TRUE AND je.entry_date >= DATE '2026-05-01' AND je.entry_date < DATE '2026-06-01' GROUP BY aa.id, aa.code, aa.name ORDER BY aa.code LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "code": "104",
    "name": "Bancos - Cuentas Corrientes",
    "saldo": "-100.00"
  },
  {
    "code": "421",
    "name": "Cuentas por Pagar Comerciales - Terceros",
    "saldo": "100.00"
  }
]
```

**SQL generada**

```sql
SELECT aa.code AS codigo_cuenta, aa.name AS nombre_cuenta, COALESCE(SUM(jed.debit), 0) - COALESCE(SUM(jed.credit), 0) AS saldo_neto FROM public.journal_entry AS je JOIN public.journal_entry_detail AS jed ON jed.entry_id = je.id JOIN public.accounting_account AS aa ON jed.account_id = aa.id WHERE (je.entry_date >= CAST('2026-05-01' AS DATE) AND je.entry_date < CAST('2026-06-01' AS DATE)) AND je.status = TRUE GROUP BY aa.code, aa.name ORDER BY codigo_cuenta LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "codigo_cuenta": "104",
    "nombre_cuenta": "Bancos - Cuentas Corrientes",
    "saldo_neto": "-100.00"
  },
  {
    "codigo_cuenta": "421",
    "nombre_cuenta": "Cuentas por Pagar Comerciales - Terceros",
    "saldo_neto": "100.00"
  }
]
```

</details>

<details><summary>TEST-171 — EX=True, VES=1.00</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=1 -->

**Pregunta**

¿Cuántos asientos registrados hubo por diario en mayo de 2026?

**SQL gold**

```sql
SELECT je.book, COUNT(*) AS total FROM journal_entry je WHERE je.status = TRUE AND je.entry_date >= DATE '2026-05-01' AND je.entry_date < DATE '2026-06-01' GROUP BY je.book ORDER BY total DESC LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "book": "Diario",
    "total": 1
  }
]
```

**SQL generada**

```sql
SELECT je.book AS diario, COUNT(DISTINCT je.id) AS total_asientos FROM public.journal_entry AS je WHERE (je.entry_date >= CAST('2026-05-01' AS DATE) AND je.entry_date < CAST('2026-06-01' AS DATE)) AND je.status = TRUE GROUP BY je.book LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "diario": "Diario",
    "total_asientos": "1"
  }
]
```

</details>

<details><summary>TEST-172 — EX=True, VES=1.00</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=1 -->

**Pregunta**

¿Qué asientos registrados no cuadraron entre debe y haber en mayo de 2026? Indica el código, la fecha, el total al debe y el total al haber de cada asiento.

**SQL gold**

```sql
SELECT je.code, je.entry_date, SUM(jed.debit) AS total_debe, SUM(jed.credit) AS total_haber FROM journal_entry je JOIN journal_entry_detail jed ON jed.entry_id = je.id WHERE je.status = TRUE AND je.entry_date >= DATE '2026-05-01' AND je.entry_date < DATE '2026-06-01' GROUP BY je.id, je.code, je.entry_date HAVING ABS(SUM(jed.debit) - SUM(jed.credit)) > 0.01 ORDER BY je.entry_date DESC LIMIT 50
```

**Respuesta SQL gold**

```json
[]
```

**SQL generada**

```sql
SELECT je.code AS codigo, je.entry_date AS fecha, COALESCE(SUM(jed.debit), 0) AS total_debe, COALESCE(SUM(jed.credit), 0) AS total_haber FROM public.journal_entry AS je JOIN public.journal_entry_detail AS jed ON jed.entry_id = je.id WHERE (je.entry_date >= CAST('2026-05-01' AS DATE) AND je.entry_date < CAST('2026-06-01' AS DATE)) AND je.status = TRUE GROUP BY je.id, je.code, je.entry_date HAVING ABS(COALESCE(SUM(jed.debit), 0) - COALESCE(SUM(jed.credit), 0)) > 0.01 LIMIT 50
```

**Respuesta SQL generada**

```json
[]
```

</details>

<details><summary>TEST-173 — EX=False, VES=0.00</summary>

<!-- sql-agent-case exact=false succeeded=false accuracy=false ves=0 -->

**Pregunta**

¿Cuál fue el saldo neto del elemento contable 5 en mayo de 2026?

**SQL gold**

```sql
SELECT COALESCE(SUM(jed.debit), 0) - COALESCE(SUM(jed.credit), 0) AS saldo FROM journal_entry je JOIN journal_entry_detail jed ON jed.entry_id = je.id JOIN accounting_account aa ON aa.id = jed.account_id WHERE je.status = TRUE AND aa.code LIKE '5%' AND je.entry_date >= DATE '2026-05-01' AND je.entry_date < DATE '2026-06-01' LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "saldo": "0"
  }
]
```

**SQL generada**

```sql
[SIN SQL]
```

**Respuesta SQL generada**

```json
[NO EJECUTADA]
```

</details>

<details><summary>TEST-174 — EX=True, VES=1.00</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=1 -->

**Pregunta**

¿Cuánto sumaron el debe y el haber por tipo de cuenta en mayo de 2026?

**SQL gold**

```sql
SELECT aa.type, SUM(jed.debit) AS total_debe, SUM(jed.credit) AS total_haber FROM journal_entry je JOIN journal_entry_detail jed ON jed.entry_id = je.id JOIN accounting_account aa ON aa.id = jed.account_id WHERE je.status = TRUE AND je.entry_date >= DATE '2026-05-01' AND je.entry_date < DATE '2026-06-01' GROUP BY aa.type ORDER BY aa.type LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "type": "Activo",
    "total_debe": "0.00",
    "total_haber": "100.00"
  },
  {
    "type": "Pasivo",
    "total_debe": "100.00",
    "total_haber": "0.00"
  }
]
```

**SQL generada**

```sql
SELECT aa.type AS tipo, COALESCE(SUM(jed.debit), 0) AS total_debe, COALESCE(SUM(jed.credit), 0) AS total_haber FROM public.journal_entry_detail AS jed JOIN public.journal_entry AS je ON jed.entry_id = je.id JOIN public.accounting_account AS aa ON jed.account_id = aa.id WHERE (je.entry_date >= CAST('2026-05-01' AS DATE) AND je.entry_date < CAST('2026-06-01' AS DATE)) AND je.status = TRUE GROUP BY aa.type LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "tipo": "Activo",
    "total_debe": "0.00",
    "total_haber": "100.00"
  },
  {
    "tipo": "Pasivo",
    "total_debe": "100.00",
    "total_haber": "0.00"
  }
]
```

</details>

<details><summary>TEST-175 — EX=True, VES=1.00</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=1 -->

**Pregunta**

¿Cuántos periodos contables con estado abierto estuvieron vigentes en algún momento de mayo de 2026?

**SQL gold**

```sql
SELECT COUNT(*) AS total FROM accounting_period ap WHERE ap.status = 'OPEN' AND ap.start_date < DATE '2026-06-01' AND ap.end_date >= DATE '2026-05-01' LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "total": 1
  }
]
```

**SQL generada**

```sql
SELECT COUNT(*) AS periodos_abiertos FROM public.accounting_period AS ap WHERE ap.status = 'OPEN' AND ap.start_date < CAST('2026-06-01' AS DATE) AND ap.end_date >= CAST('2026-05-01' AS DATE) LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "periodos_abiertos": "1"
  }
]
```

</details>

<details><summary>TEST-176 — EX=True, VES=1.00</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=1 -->

**Pregunta**

¿Cuál fue el importe total de los comprobantes emitidos en junio de 2026?

**SQL gold**

```sql
SELECT COALESCE(SUM(si.total_amount), 0) AS total FROM sales_invoice si WHERE si.status = 'Issued' AND si.issued_at >= DATE '2026-06-01' AND si.issued_at < DATE '2026-07-01' LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "total": "165.00"
  }
]
```

**SQL generada**

```sql
SELECT COALESCE(SUM(si.total_amount), 0) AS total_importe FROM public.sales_invoice AS si WHERE si.issued_at >= CAST('2026-06-01' AS DATE) AND si.issued_at < CAST('2026-07-01' AS DATE) LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "total_importe": "165.00"
  }
]
```

</details>

<details><summary>TEST-177 — EX=True, VES=0.98</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=0.98492000000000002 -->

**Pregunta**

¿Cuánto se facturó por cada tipo de comprobante en junio de 2026?

**SQL gold**

```sql
SELECT si.voucher_type, SUM(si.total_amount) AS total FROM sales_invoice si WHERE si.status = 'Issued' AND si.issued_at >= DATE '2026-06-01' AND si.issued_at < DATE '2026-07-01' GROUP BY si.voucher_type ORDER BY total DESC LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "voucher_type": "Boleta",
    "total": "110.00"
  },
  {
    "voucher_type": "Factura",
    "total": "55.00"
  }
]
```

**SQL generada**

```sql
SELECT si.voucher_type AS tipo_comprobante, SUM(si.total_amount) AS total_facturado FROM public.sales_invoice AS si WHERE si.issued_at >= CAST('2026-06-01' AS DATE) AND si.issued_at < CAST('2026-07-01' AS DATE) GROUP BY si.voucher_type LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "tipo_comprobante": "Boleta",
    "total_facturado": "110.00"
  },
  {
    "tipo_comprobante": "Factura",
    "total_facturado": "55.00"
  }
]
```

</details>

<details><summary>TEST-178 — EX=True, VES=1.00</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=0.99657399999999996 -->

**Pregunta**

¿Cuánto se cobró por cada medio de pago en junio de 2026?

**SQL gold**

```sql
SELECT pt.name AS medio, SUM(sp.amount) AS total FROM sales_payment sp JOIN payment_type pt ON pt.id = sp.payment_type_id WHERE sp.paid_at >= DATE '2026-06-01' AND sp.paid_at < DATE '2026-07-01' GROUP BY pt.id, pt.name ORDER BY total DESC LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "medio": "Tarjeta",
    "total": "95.00"
  },
  {
    "medio": "Efectivo",
    "total": "70.00"
  }
]
```

**SQL generada**

```sql
SELECT pt.name AS medio_pago, COALESCE(SUM(sp.amount), 0) AS total_cobrado FROM public.sales_payment AS sp JOIN public.payment_type AS pt ON sp.payment_type_id = pt.id WHERE sp.paid_at >= CAST('2026-06-01' AS DATE) AND sp.paid_at < CAST('2026-07-01' AS DATE) GROUP BY pt.name LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "medio_pago": "Efectivo",
    "total_cobrado": "70.00"
  },
  {
    "medio_pago": "Tarjeta",
    "total_cobrado": "95.00"
  }
]
```

</details>

<details><summary>TEST-179 — EX=True, VES=0.99</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=0.98786099999999999 -->

**Pregunta**

¿Cuántos pedidos cerrados para llevar hubo en junio de 2026?

**SQL gold**

```sql
SELECT COUNT(*) AS total FROM sales_order so WHERE so.order_type = 'Llevar' AND so.status = 'Closed' AND so.ordered_at >= DATE '2026-06-01' AND so.ordered_at < DATE '2026-07-01' LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "total": 1
  }
]
```

**SQL generada**

```sql
SELECT COUNT(*) AS total_pedidos_cerrados_para_llevar FROM public.sales_order AS so WHERE so.order_type = 'Llevar' AND so.status = 'Closed' AND so.ordered_at >= CAST('2026-06-01 00:00:00' AS TIMESTAMP) AND so.ordered_at < CAST('2026-07-01 00:00:00' AS TIMESTAMP) LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "total_pedidos_cerrados_para_llevar": "1"
  }
]
```

</details>

<details><summary>TEST-180 — EX=True, VES=1.00</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=1 -->

**Pregunta**

¿Qué productos vendieron más unidades en pedidos cerrados durante junio de 2026?

**SQL gold**

```sql
SELECT p.name, SUM(oi.quantity) AS unidades FROM sales_order so JOIN order_item oi ON oi.order_id = so.id JOIN product p ON p.id = oi.product_id WHERE so.status = 'Closed' AND p.sellable = TRUE AND so.ordered_at >= DATE '2026-06-01' AND so.ordered_at < DATE '2026-07-01' GROUP BY p.id, p.name ORDER BY unidades DESC LIMIT 5
```

**Respuesta SQL gold**

```json
[
  {
    "name": "Pollo a la brasa de prueba",
    "unidades": 3
  }
]
```

**SQL generada**

```sql
SELECT p.name AS producto, SUM(oi.quantity) AS unidades_vendidas FROM public.sales_order AS so JOIN public.order_item AS oi ON oi.order_id = so.id JOIN public.product AS p ON p.id = oi.product_id WHERE so.status = 'Closed' AND so.ordered_at >= CAST('2026-06-01 00:00:00' AS TIMESTAMP) AND so.ordered_at < CAST('2026-07-01 00:00:00' AS TIMESTAMP) GROUP BY p.name ORDER BY unidades_vendidas DESC LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "producto": "Pollo a la brasa de prueba",
    "unidades_vendidas": "3"
  }
]
```

</details>

<details><summary>TEST-181 — EX=True, VES=0.94</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=0.93772100000000003 -->

**Pregunta**

¿Cuál fue el total vendido por canal de pedido en junio de 2026?

**SQL gold**

```sql
SELECT so.order_type, SUM(oi.subtotal) AS total FROM sales_order so JOIN order_item oi ON oi.order_id = so.id WHERE so.status = 'Closed' AND so.ordered_at >= DATE '2026-06-01' AND so.ordered_at < DATE '2026-07-01' GROUP BY so.order_type ORDER BY total DESC LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "order_type": "Mesa",
    "total": "110.00"
  },
  {
    "order_type": "Llevar",
    "total": "55.00"
  }
]
```

**SQL generada**

```sql
SELECT so.order_type AS canal, COALESCE(SUM(si.total_amount), 0) AS total_vendido FROM public.sales_invoice AS si JOIN public.sales_order AS so ON si.order_id = so.id WHERE si.issued_at >= CAST('2026-06-01' AS DATE) AND si.issued_at < CAST('2026-07-01' AS DATE) GROUP BY so.order_type LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "canal": "Llevar",
    "total_vendido": "55.00"
  },
  {
    "canal": "Mesa",
    "total_vendido": "110.00"
  }
]
```

</details>

<details><summary>TEST-182 — EX=True, VES=1.00</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=1 -->

**Pregunta**

¿Cuántos pedidos cerrados se atendieron en cada mesa durante junio de 2026?

**SQL gold**

```sql
SELECT dt.number AS mesa, COUNT(DISTINCT so.id) AS pedidos FROM sales_order so JOIN order_table ot ON ot.order_id = so.id JOIN dining_table dt ON dt.id = ot.table_id WHERE so.status = 'Closed' AND so.order_type = 'Mesa' AND so.ordered_at >= DATE '2026-06-01' AND so.ordered_at < DATE '2026-07-01' GROUP BY dt.id, dt.number ORDER BY dt.number LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "mesa": 99,
    "pedidos": 1
  }
]
```

**SQL generada**

```sql
SELECT dt.number AS mesa, COUNT(*) AS pedidos_cerrados FROM public.sales_order AS so JOIN public.order_table AS ot ON ot.order_id = so.id JOIN public.dining_table AS dt ON dt.id = ot.table_id WHERE so.status = 'Closed' AND so.ordered_at >= CAST('2026-06-01' AS DATE) AND so.ordered_at < CAST('2026-07-01' AS DATE) GROUP BY dt.number ORDER BY mesa LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "mesa": "99",
    "pedidos_cerrados": "1"
  }
]
```

</details>

<details><summary>TEST-183 — EX=False, VES=0.00</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=false ves=0 -->

**Pregunta**

¿Cuál fue el total de facturas de compra activas en junio de 2026?

**SQL gold**

```sql
SELECT COALESCE(SUM(pi.total_amount), 0) AS total FROM purchase_invoice pi WHERE pi.active = TRUE AND pi.issued_at >= DATE '2026-06-01' AND pi.issued_at < DATE '2026-07-01' LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "total": "236.00"
  }
]
```

**SQL generada**

```sql
SELECT COUNT(*) AS total_facturas FROM public.purchase_invoice AS pi WHERE pi.active = TRUE AND pi.issued_at >= CAST('2026-06-01' AS DATE) AND pi.issued_at < CAST('2026-07-01' AS DATE) LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "total_facturas": "1"
  }
]
```

</details>

<details><summary>TEST-184 — EX=True, VES=1.00</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=1 -->

**Pregunta**

¿Cuánto se compró a cada proveedor en junio de 2026?

**SQL gold**

```sql
SELECT s.business_name AS proveedor, SUM(pi.total_amount) AS total FROM purchase_invoice pi JOIN supplier s ON s.id = pi.supplier_id WHERE pi.active = TRUE AND pi.issued_at >= DATE '2026-06-01' AND pi.issued_at < DATE '2026-07-01' GROUP BY s.id, s.business_name ORDER BY total DESC LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "proveedor": "Avícola Buen Sabor de Prueba",
    "total": "236.00"
  }
]
```

**SQL generada**

```sql
SELECT s.business_name AS proveedor, COALESCE(SUM(pi.total_amount), 0) AS total_comprado FROM public.purchase_invoice AS pi JOIN public.supplier AS s ON pi.supplier_id = s.id WHERE pi.issued_at >= CAST('2026-06-01' AS DATE) AND pi.issued_at < CAST('2026-07-01' AS DATE) AND pi.active = TRUE GROUP BY s.business_name ORDER BY total_comprado DESC LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "proveedor": "Avícola Buen Sabor de Prueba",
    "total_comprado": "236.00"
  }
]
```

</details>

<details><summary>TEST-185 — EX=True, VES=1.00</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=1 -->

**Pregunta**

¿Cuánto se pagó por cada medio de pago a proveedores en junio de 2026?

**SQL gold**

```sql
SELECT pt.name AS medio, SUM(pp.amount) AS total FROM purchase_payment pp JOIN payment_type pt ON pt.id = pp.payment_type_id WHERE pp.paid_at >= DATE '2026-06-01' AND pp.paid_at < DATE '2026-07-01' GROUP BY pt.id, pt.name ORDER BY total DESC LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "medio": "Efectivo",
    "total": "100.00"
  }
]
```

**SQL generada**

```sql
SELECT pt.name AS medio_pago, COALESCE(SUM(pp.amount), 0) AS total_pagado FROM public.purchase_payment AS pp JOIN public.payment_type AS pt ON pp.payment_type_id = pt.id JOIN public.purchase_invoice AS pi ON pp.purchase_invoice_id = pi.id WHERE pp.paid_at >= CAST('2026-06-01' AS DATE) AND pp.paid_at < CAST('2026-07-01' AS DATE) GROUP BY pt.name LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "medio_pago": "Efectivo",
    "total_pagado": "100.00"
  }
]
```

</details>

<details><summary>TEST-186 — EX=True, VES=0.97</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=0.97046399999999999 -->

**Pregunta**

¿Cuánto se gastó por categoría en compras informales durante junio de 2026?

**SQL gold**

```sql
SELECT ip.expense_category, SUM(ip.amount_paid) AS total FROM informal_purchase ip WHERE ip.annulled = FALSE AND ip.date >= DATE '2026-06-01' AND ip.date < DATE '2026-07-01' GROUP BY ip.expense_category ORDER BY total DESC LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "expense_category": "CleaningSupplies",
    "total": "38.00"
  }
]
```

**SQL generada**

```sql
SELECT ip.expense_category AS categoria, COALESCE(SUM(ip.amount_paid), 0) AS total_gastado FROM public.informal_purchase AS ip WHERE ip.date >= CAST('2026-06-01' AS DATE) AND ip.date < CAST('2026-07-01' AS DATE) GROUP BY ip.expense_category LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "categoria": "CleaningSupplies",
    "total_gastado": "38.00"
  }
]
```

</details>

<details><summary>TEST-187 — EX=True, VES=1.00</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=0.99554600000000004 -->

**Pregunta**

¿Cuántas órdenes de compra hubo por estado en junio de 2026?

**SQL gold**

```sql
SELECT po.status, COUNT(*) AS total FROM purchase_order po WHERE po.issued_at >= DATE '2026-06-01' AND po.issued_at < DATE '2026-07-01' GROUP BY po.status ORDER BY total DESC LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "status": "Pending",
    "total": 1
  },
  {
    "status": "FullyReceived",
    "total": 1
  }
]
```

**SQL generada**

```sql
SELECT po.status AS estado, COUNT(*) AS total_ordenes FROM public.purchase_order AS po WHERE po.issued_at >= CAST('2026-06-01' AS DATE) AND po.issued_at < CAST('2026-07-01' AS DATE) GROUP BY po.status LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "estado": "Pending",
    "total_ordenes": "1"
  },
  {
    "estado": "FullyReceived",
    "total_ordenes": "1"
  }
]
```

</details>

<details><summary>TEST-188 — EX=True, VES=1.00</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=1 -->

**Pregunta**

¿Cuántas unidades recibidas hubo por producto en órdenes de compra de junio de 2026?

**SQL gold**

```sql
SELECT p.name, SUM(poi.quantity_received) AS unidades FROM purchase_order po JOIN purchase_order_item poi ON poi.purchase_order_id = po.id JOIN product p ON p.id = poi.product_id WHERE po.issued_at >= DATE '2026-06-01' AND po.issued_at < DATE '2026-07-01' GROUP BY p.id, p.name ORDER BY unidades DESC LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "name": "Pollo entero de prueba",
    "unidades": "20.00"
  }
]
```

**SQL generada**

```sql
SELECT p.id AS product_id, p.name AS product_name, COALESCE(SUM(poi.quantity_received), 0) AS total_received FROM public.purchase_order_item AS poi JOIN public.purchase_order AS po ON poi.purchase_order_id = po.id JOIN public.product AS p ON poi.product_id = p.id WHERE po.issued_at >= CAST('2026-06-01' AS DATE) AND po.issued_at < CAST('2026-07-01' AS DATE) GROUP BY p.id, p.name LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "product_id": "21",
    "product_name": "Pollo entero de prueba",
    "total_received": "20.00"
  }
]
```

</details>

<details><summary>TEST-189 — EX=True, VES=1.00</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=1 -->

**Pregunta**

¿Qué facturas de compra activas tienen saldo pendiente en junio de 2026? Indica el proveedor, la serie, el número y el saldo pendiente de cada factura.

**SQL gold**

```sql
SELECT s.business_name AS proveedor, pi.series, pi.number, pi.total_amount - COALESCE(SUM(pp.amount), 0) AS saldo_pendiente FROM purchase_invoice pi JOIN supplier s ON s.id = pi.supplier_id LEFT JOIN purchase_payment pp ON pp.purchase_invoice_id = pi.id WHERE pi.active = TRUE AND pi.issued_at >= DATE '2026-06-01' AND pi.issued_at < DATE '2026-07-01' GROUP BY s.id, s.business_name, pi.id, pi.series, pi.number, pi.total_amount HAVING pi.total_amount - COALESCE(SUM(pp.amount), 0) > 0 ORDER BY saldo_pendiente DESC LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "proveedor": "Avícola Buen Sabor de Prueba",
    "series": "F026",
    "number": 990006,
    "saldo_pendiente": "136.00"
  }
]
```

**SQL generada**

```sql
SELECT s.business_name AS proveedor, pi.series AS series, pi.number AS number, (pi.total_amount - COALESCE(SUM(pp.amount), 0)) AS saldo_pendiente FROM public.purchase_invoice AS pi JOIN public.supplier AS s ON pi.supplier_id = s.id LEFT JOIN public.purchase_payment AS pp ON pp.purchase_invoice_id = pi.id WHERE pi.active = TRUE AND pi.issued_at >= CAST('2026-06-01' AS DATE) AND pi.issued_at < CAST('2026-07-01' AS DATE) GROUP BY s.business_name, pi.series, pi.number, pi.total_amount HAVING (pi.total_amount - COALESCE(SUM(pp.amount), 0)) > 0 LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "proveedor": "Avícola Buen Sabor de Prueba",
    "series": "F026",
    "number": "990006",
    "saldo_pendiente": "136.00"
  }
]
```

</details>

<details><summary>TEST-190 — EX=True, VES=0.98</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=0.98445800000000006 -->

**Pregunta**

¿Cuál fue el total de egresos de caja en junio de 2026?

**SQL gold**

```sql
SELECT COALESCE(SUM(cm.amount), 0) AS total FROM cash_movement cm WHERE cm.type = 'EXPENSE' AND cm.created_at >= DATE '2026-06-01' AND cm.created_at < DATE '2026-07-01' LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "total": "45.00"
  }
]
```

**SQL generada**

```sql
SELECT COALESCE(SUM(cm.amount), 0) AS total_egresos FROM public.cash_movement AS cm JOIN public.cash_session AS cs ON cm.session_id = cs.id WHERE cm.type = 'EXPENSE' AND cm.created_at >= CAST('2026-06-01' AS DATE) AND cm.created_at < CAST('2026-07-01' AS DATE) LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "total_egresos": "45.00"
  }
]
```

</details>

<details><summary>TEST-191 — EX=False, VES=0.00</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=false ves=0 -->

**Pregunta**

¿Cuál fue el total de ingresos registrados en caja en junio de 2026?

**SQL gold**

```sql
SELECT COALESCE(SUM(cm.amount), 0) AS total FROM cash_movement cm WHERE cm.type = 'INCOME' AND cm.created_at >= DATE '2026-06-01' AND cm.created_at < DATE '2026-07-01' LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "total": "120.00"
  }
]
```

**SQL generada**

```sql
SELECT COALESCE(SUM(cs.sales_cash), 0) + COALESCE(SUM(cs.sales_other), 0) AS total_ingresos FROM public.cash_session AS cs WHERE cs.closed_at >= CAST('2026-06-01' AS DATE) AND cs.closed_at < CAST('2026-07-01' AS DATE) LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "total_ingresos": "1270.00"
  }
]
```

</details>

<details><summary>TEST-192 — EX=True, VES=1.00</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=1 -->

**Pregunta**

¿Cuántas sesiones cerradas tuvo cada caja durante junio de 2026?

**SQL gold**

```sql
SELECT cr.name AS caja, COUNT(*) AS sesiones FROM cash_session cs JOIN cash_register cr ON cr.id = cs.cash_register_id WHERE cs.status = 'CLOSED' AND cs.closed_at >= DATE '2026-06-01' AND cs.closed_at < DATE '2026-07-01' GROUP BY cr.id, cr.name ORDER BY sesiones DESC LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "caja": "Caja de Prueba",
    "sesiones": 1
  }
]
```

**SQL generada**

```sql
SELECT cr.name AS caja, COUNT(cs.id) AS sesiones_cerradas FROM public.cash_session AS cs JOIN public.cash_register AS cr ON cs.cash_register_id = cr.id WHERE cs.status = 'CLOSED' AND cs.closed_at >= CAST('2026-06-01' AS DATE) AND cs.closed_at < CAST('2026-07-01' AS DATE) GROUP BY cr.name ORDER BY caja LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "caja": "Caja de Prueba",
    "sesiones_cerradas": "1"
  }
]
```

</details>

<details><summary>TEST-193 — EX=True, VES=0.97</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=0.96788200000000002 -->

**Pregunta**

¿Cuánto se registró en ventas en efectivo y otros medios, desglosado por caja, en las sesiones cerradas durante junio de 2026?

**SQL gold**

```sql
SELECT cr.name AS caja, SUM(cs.sales_cash) AS ventas_efectivo, SUM(cs.sales_other) AS ventas_otros FROM cash_session cs JOIN cash_register cr ON cr.id = cs.cash_register_id WHERE cs.status = 'CLOSED' AND cs.closed_at >= DATE '2026-06-01' AND cs.closed_at < DATE '2026-07-01' GROUP BY cr.id, cr.name ORDER BY caja LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "caja": "Caja de Prueba",
    "ventas_efectivo": "850.00",
    "ventas_otros": "420.00"
  }
]
```

**SQL generada**

```sql
SELECT cr.name AS caja, COALESCE(SUM(cs.sales_cash), 0) AS total_efectivo, COALESCE(SUM(cs.sales_other), 0) AS total_otros FROM public.cash_session AS cs JOIN public.cash_register AS cr ON cs.cash_register_id = cr.id WHERE cs.status = 'CLOSED' AND cs.closed_at >= CAST('2026-06-01' AS DATE) AND cs.closed_at < CAST('2026-07-01' AS DATE) GROUP BY cr.name LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "caja": "Caja de Prueba",
    "total_efectivo": "850.00",
    "total_otros": "420.00"
  }
]
```

</details>

<details><summary>TEST-194 — EX=True, VES=1.00</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=1 -->

**Pregunta**

¿Cuál fue la suma de las diferencias de cierre de las sesiones cerradas en junio de 2026?

**SQL gold**

```sql
SELECT COALESCE(SUM(cs.difference), 0) AS diferencia FROM cash_session cs WHERE cs.status = 'CLOSED' AND cs.closed_at >= DATE '2026-06-01' AND cs.closed_at < DATE '2026-07-01' LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "diferencia": "-5.00"
  }
]
```

**SQL generada**

```sql
SELECT SUM(cs.difference) AS total_diferencia FROM public.cash_session AS cs WHERE cs.status = 'CLOSED' AND cs.closed_at >= CAST('2026-06-01' AS DATE) AND cs.closed_at < CAST('2026-07-01' AS DATE) LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "total_diferencia": "-5.00"
  }
]
```

</details>

<details><summary>TEST-195 — EX=True, VES=0.99</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=0.98500500000000002 -->

**Pregunta**

¿Cuánto dinero se movió por tipo de movimiento de caja en junio de 2026?

**SQL gold**

```sql
SELECT cm.type, SUM(cm.amount) AS total FROM cash_movement cm WHERE cm.created_at >= DATE '2026-06-01' AND cm.created_at < DATE '2026-07-01' GROUP BY cm.type ORDER BY total DESC LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "type": "INCOME",
    "total": "120.00"
  },
  {
    "type": "EXPENSE",
    "total": "45.00"
  }
]
```

**SQL generada**

```sql
SELECT cm.type AS type, SUM(cm.amount) AS total_amount FROM public.cash_movement AS cm WHERE cm.created_at >= CAST('2026-06-01' AS DATE) AND cm.created_at < CAST('2026-07-01' AS DATE) GROUP BY cm.type LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "type": "INCOME",
    "total_amount": "120.00"
  },
  {
    "type": "EXPENSE",
    "total_amount": "45.00"
  }
]
```

</details>

<details><summary>TEST-196 — EX=True, VES=0.99</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=0.99048199999999997 -->

**Pregunta**

¿Cuál fue el importe de los egresos manuales de caja, desglosado por caja registradora, en junio de 2026?

**SQL gold**

```sql
SELECT cr.name AS caja, SUM(cm.amount) AS egresos FROM cash_movement cm JOIN cash_session cs ON cs.id = cm.session_id JOIN cash_register cr ON cr.id = cs.cash_register_id WHERE cm.type = 'EXPENSE' AND cm.created_at >= DATE '2026-06-01' AND cm.created_at < DATE '2026-07-01' GROUP BY cr.id, cr.name ORDER BY egresos DESC LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "caja": "Caja de Prueba",
    "egresos": "45.00"
  }
]
```

**SQL generada**

```sql
SELECT cr.name AS caja_registradora, COALESCE(SUM(cm.amount), 0) AS total_egresos_manual FROM public.cash_movement AS cm JOIN public.cash_session AS cs ON cm.session_id = cs.id JOIN public.cash_register AS cr ON cs.cash_register_id = cr.id WHERE cm.type = 'EXPENSE' AND cm.created_at >= CAST('2026-06-01' AS DATE) AND cm.created_at < CAST('2026-07-01' AS DATE) GROUP BY cr.name ORDER BY caja_registradora LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "caja_registradora": "Caja de Prueba",
    "total_egresos_manual": "45.00"
  }
]
```

</details>

<details><summary>TEST-197 — EX=True, VES=1.00</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=0.99612999999999996 -->

**Pregunta**

¿Cuántos movimientos y qué cantidad hubo por tipo de movimiento de inventario en junio de 2026?

**SQL gold**

```sql
SELECT im.movement_type, COUNT(*) AS movimientos, SUM(im.quantity) AS cantidad FROM inventory_movement im WHERE im.moved_at >= DATE '2026-06-01' AND im.moved_at < DATE '2026-07-01' GROUP BY im.movement_type ORDER BY movimientos DESC LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "movement_type": "Purchase",
    "movimientos": 1,
    "cantidad": "20.00"
  },
  {
    "movement_type": "Sale",
    "movimientos": 1,
    "cantidad": "2.00"
  },
  {
    "movement_type": "Shrinkage",
    "movimientos": 1,
    "cantidad": "1.00"
  },
  {
    "movement_type": "Adjustment",
    "movimientos": 1,
    "cantidad": "3.00"
  }
]
```

**SQL generada**

```sql
SELECT im.movement_type AS tipo_movimiento, COUNT(*) AS cantidad_movimientos, COALESCE(SUM(im.quantity), 0) AS total_cantidad FROM public.inventory_movement AS im WHERE im.moved_at >= CAST('2026-06-01' AS DATE) AND im.moved_at < CAST('2026-07-01' AS DATE) GROUP BY im.movement_type LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "tipo_movimiento": "Purchase",
    "cantidad_movimientos": "1",
    "total_cantidad": "20.00"
  },
  {
    "tipo_movimiento": "Sale",
    "cantidad_movimientos": "1",
    "total_cantidad": "2.00"
  },
  {
    "tipo_movimiento": "Shrinkage",
    "cantidad_movimientos": "1",
    "total_cantidad": "1.00"
  },
  {
    "tipo_movimiento": "Adjustment",
    "cantidad_movimientos": "1",
    "total_cantidad": "3.00"
  }
]
```

</details>

<details><summary>TEST-198 — EX=True, VES=1.00</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=1 -->

**Pregunta**

¿Qué productos tuvieron salidas por venta y cuántas unidades en junio de 2026?

**SQL gold**

```sql
SELECT p.name, SUM(im.quantity) AS cantidad FROM inventory_movement im JOIN product p ON p.id = im.product_id WHERE im.movement_type = 'Sale' AND im.moved_at >= DATE '2026-06-01' AND im.moved_at < DATE '2026-07-01' GROUP BY p.id, p.name ORDER BY cantidad DESC LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "name": "Pollo a la brasa de prueba",
    "cantidad": "2.00"
  }
]
```

**SQL generada**

```sql
SELECT p.name AS producto, COALESCE(SUM(im.quantity), 0) AS unidades_vendidas FROM public.inventory_movement AS im JOIN public.product AS p ON im.product_id = p.id WHERE im.movement_type = 'Sale' AND im.moved_at >= CAST('2026-06-01 00:00:00' AS TIMESTAMP) AND im.moved_at < CAST('2026-07-01 00:00:00' AS TIMESTAMP) GROUP BY p.name ORDER BY unidades_vendidas DESC LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "producto": "Pollo a la brasa de prueba",
    "unidades_vendidas": "2.00"
  }
]
```

</details>

<details><summary>TEST-199 — EX=True, VES=0.99</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=0.985236 -->

**Pregunta**

¿Qué productos tuvieron mermas y qué cantidad en junio de 2026?

**SQL gold**

```sql
SELECT p.name, SUM(im.quantity) AS cantidad FROM inventory_movement im JOIN product p ON p.id = im.product_id WHERE im.movement_type = 'Shrinkage' AND im.moved_at >= DATE '2026-06-01' AND im.moved_at < DATE '2026-07-01' GROUP BY p.id, p.name ORDER BY cantidad DESC LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "name": "Pollo entero de prueba",
    "cantidad": "1.00"
  }
]
```

**SQL generada**

```sql
SELECT p.name AS name, SUM(im.quantity) AS total_merma FROM public.inventory_movement AS im JOIN public.product AS p ON im.product_id = p.id WHERE im.movement_type = 'Shrinkage' AND im.moved_at >= CAST('2026-06-01' AS DATE) AND im.moved_at < CAST('2026-07-01' AS DATE) GROUP BY p.name LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "name": "Pollo entero de prueba",
    "total_merma": "1.00"
  }
]
```

</details>

<details><summary>TEST-200 — EX=True, VES=0.49</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=0.48915799999999998 -->

**Pregunta**

¿Qué insumos ingresaron por compras y en qué cantidad durante junio de 2026?

**SQL gold**

```sql
SELECT p.name, SUM(im.quantity) AS cantidad FROM inventory_movement im JOIN product p ON p.id = im.product_id WHERE im.movement_type = 'Purchase' AND im.moved_at >= DATE '2026-06-01' AND im.moved_at < DATE '2026-07-01' GROUP BY p.id, p.name ORDER BY cantidad DESC LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "name": "Pollo entero de prueba",
    "cantidad": "20.00"
  }
]
```

**SQL generada**

```sql
SELECT p.name AS insumo, COALESCE(SUM(im.quantity), 0) AS cantidad FROM public.inventory_movement AS im JOIN public.product AS p ON im.product_id = p.id WHERE im.movement_type = 'Purchase' AND im.moved_at >= CAST('2026-06-01' AS DATE) AND im.moved_at < CAST('2026-07-01' AS DATE) GROUP BY p.name ORDER BY insumo LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "insumo": "Pollo entero de prueba",
    "cantidad": "20.00"
  }
]
```

</details>

<details><summary>TEST-201 — EX=True, VES=1.00</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=1 -->

**Pregunta**

¿Cuántas transformaciones no anuladas hubo en junio de 2026?

**SQL gold**

```sql
SELECT COUNT(*) AS total FROM transformation t WHERE t.annulled = FALSE AND t.date >= DATE '2026-06-01' AND t.date < DATE '2026-07-01' LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "total": 1
  }
]
```

**SQL generada**

```sql
SELECT COUNT(*) AS total_transformaciones FROM public.transformation AS t WHERE t.annulled = FALSE AND t.date >= CAST('2026-06-01' AS DATE) AND t.date < CAST('2026-07-01' AS DATE) LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "total_transformaciones": "1"
  }
]
```

</details>

<details><summary>TEST-202 — EX=True, VES=0.98</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=0.98134699999999997 -->

**Pregunta**

¿Qué cantidades de tipo Consumo y Producido hubo en transformaciones no anuladas durante junio de 2026?

**SQL gold**

```sql
SELECT ti.item_type, SUM(ti.quantity) AS cantidad FROM transformation t JOIN transformation_item ti ON ti.transformation_id = t.id WHERE t.annulled = FALSE AND t.date >= DATE '2026-06-01' AND t.date < DATE '2026-07-01' GROUP BY ti.item_type ORDER BY ti.item_type LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "item_type": "Consumo",
    "cantidad": "5.00"
  },
  {
    "item_type": "Producido",
    "cantidad": "2.00"
  }
]
```

**SQL generada**

```sql
SELECT ti.item_type AS tipo, COALESCE(SUM(ti.quantity), 0) AS cantidad FROM public.transformation_item AS ti JOIN public.transformation AS t ON ti.transformation_id = t.id WHERE t.annulled = FALSE AND t.date >= CAST('2026-06-01' AS DATE) AND t.date < CAST('2026-07-01' AS DATE) AND ti.item_type IN ('Consumo', 'Producido') GROUP BY ti.item_type LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "tipo": "Consumo",
    "cantidad": "5.00"
  },
  {
    "tipo": "Producido",
    "cantidad": "2.00"
  }
]
```

</details>

<details><summary>TEST-203 — EX=True, VES=0.73</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=0.73271600000000003 -->

**Pregunta**

¿Qué productos tuvieron ajustes de inventario y en qué cantidad en junio de 2026?

**SQL gold**

```sql
SELECT p.name, SUM(im.quantity) AS cantidad FROM inventory_movement im JOIN product p ON p.id = im.product_id WHERE im.movement_type = 'Adjustment' AND im.moved_at >= DATE '2026-06-01' AND im.moved_at < DATE '2026-07-01' GROUP BY p.id, p.name ORDER BY cantidad DESC LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "name": "Pollo entero de prueba",
    "cantidad": "3.00"
  }
]
```

**SQL generada**

```sql
SELECT p.name AS producto, COALESCE(SUM(im.quantity), 0) AS cantidad_ajustada FROM public.inventory_movement AS im JOIN public.product AS p ON im.product_id = p.id WHERE im.movement_type = 'Adjustment' AND im.moved_at >= CAST('2026-06-01' AS DATE) AND im.moved_at < CAST('2026-07-01' AS DATE) GROUP BY p.name LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "producto": "Pollo entero de prueba",
    "cantidad_ajustada": "3.00"
  }
]
```

</details>

<details><summary>TEST-204 — EX=True, VES=1.00</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=1 -->

**Pregunta**

¿Cuánto sumaron el debe y el haber de los asientos registrados en junio de 2026?

**SQL gold**

```sql
SELECT COALESCE(SUM(jed.debit), 0) AS total_debe, COALESCE(SUM(jed.credit), 0) AS total_haber FROM journal_entry je JOIN journal_entry_detail jed ON jed.entry_id = je.id WHERE je.status = TRUE AND je.entry_date >= DATE '2026-06-01' AND je.entry_date < DATE '2026-07-01' LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "total_debe": "100.00",
    "total_haber": "100.00"
  }
]
```

**SQL generada**

```sql
SELECT COALESCE(SUM(jed.debit), 0) AS total_debe, COALESCE(SUM(jed.credit), 0) AS total_haber FROM public.journal_entry AS je JOIN public.journal_entry_detail AS jed ON jed.entry_id = je.id WHERE (je.entry_date >= CAST('2026-06-01' AS DATE) AND je.entry_date < CAST('2026-07-01' AS DATE)) AND je.status = TRUE LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "total_debe": "100.00",
    "total_haber": "100.00"
  }
]
```

</details>

<details><summary>TEST-205 — EX=True, VES=1.00</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=0.99833300000000003 -->

**Pregunta**

¿Cuál fue el saldo neto por cuenta contable en junio de 2026?

**SQL gold**

```sql
SELECT aa.code, aa.name, SUM(jed.debit) - SUM(jed.credit) AS saldo FROM journal_entry je JOIN journal_entry_detail jed ON jed.entry_id = je.id JOIN accounting_account aa ON aa.id = jed.account_id WHERE je.status = TRUE AND je.entry_date >= DATE '2026-06-01' AND je.entry_date < DATE '2026-07-01' GROUP BY aa.id, aa.code, aa.name ORDER BY aa.code LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "code": "104",
    "name": "Bancos - Cuentas Corrientes",
    "saldo": "-100.00"
  },
  {
    "code": "421",
    "name": "Cuentas por Pagar Comerciales - Terceros",
    "saldo": "100.00"
  }
]
```

**SQL generada**

```sql
SELECT aa.code AS code, aa.name AS name, COALESCE(SUM(jed.debit), 0) - COALESCE(SUM(jed.credit), 0) AS saldo_neto FROM public.journal_entry AS je JOIN public.journal_entry_detail AS jed ON jed.entry_id = je.id JOIN public.accounting_account AS aa ON jed.account_id = aa.id WHERE (je.entry_date >= CAST('2026-06-01' AS DATE) AND je.entry_date < CAST('2026-07-01' AS DATE)) AND je.status = TRUE GROUP BY aa.code, aa.name LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "code": "104",
    "name": "Bancos - Cuentas Corrientes",
    "saldo_neto": "-100.00"
  },
  {
    "code": "421",
    "name": "Cuentas por Pagar Comerciales - Terceros",
    "saldo_neto": "100.00"
  }
]
```

</details>

<details><summary>TEST-206 — EX=True, VES=1.00</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=0.997116 -->

**Pregunta**

¿Cuántos asientos registrados hubo por diario en junio de 2026?

**SQL gold**

```sql
SELECT je.book, COUNT(*) AS total FROM journal_entry je WHERE je.status = TRUE AND je.entry_date >= DATE '2026-06-01' AND je.entry_date < DATE '2026-07-01' GROUP BY je.book ORDER BY total DESC LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "book": "Diario",
    "total": 1
  }
]
```

**SQL generada**

```sql
SELECT je.book AS diario, COUNT(DISTINCT je.id) AS total_asientos FROM public.journal_entry AS je WHERE (je.entry_date >= CAST('2026-06-01' AS DATE) AND je.entry_date < CAST('2026-07-01' AS DATE)) AND je.status = TRUE GROUP BY je.book LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "diario": "Diario",
    "total_asientos": "1"
  }
]
```

</details>

<details><summary>TEST-207 — EX=True, VES=1.00</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=1 -->

**Pregunta**

¿Qué asientos registrados no cuadraron entre debe y haber en junio de 2026? Indica el código, la fecha, el total al debe y el total al haber de cada asiento.

**SQL gold**

```sql
SELECT je.code, je.entry_date, SUM(jed.debit) AS total_debe, SUM(jed.credit) AS total_haber FROM journal_entry je JOIN journal_entry_detail jed ON jed.entry_id = je.id WHERE je.status = TRUE AND je.entry_date >= DATE '2026-06-01' AND je.entry_date < DATE '2026-07-01' GROUP BY je.id, je.code, je.entry_date HAVING ABS(SUM(jed.debit) - SUM(jed.credit)) > 0.01 ORDER BY je.entry_date DESC LIMIT 50
```

**Respuesta SQL gold**

```json
[]
```

**SQL generada**

```sql
SELECT je.code AS codigo, je.entry_date AS fecha, COALESCE(SUM(jed.debit), 0) AS total_debe, COALESCE(SUM(jed.credit), 0) AS total_haber FROM public.journal_entry AS je JOIN public.journal_entry_detail AS jed ON jed.entry_id = je.id WHERE (je.entry_date >= CAST('2026-06-01' AS DATE) AND je.entry_date < CAST('2026-07-01' AS DATE)) AND je.status = TRUE GROUP BY je.id, je.code, je.entry_date HAVING ABS(COALESCE(SUM(jed.debit), 0) - COALESCE(SUM(jed.credit), 0)) > 0.01 LIMIT 50
```

**Respuesta SQL generada**

```json
[]
```

</details>

<details><summary>TEST-208 — EX=True, VES=0.99</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=0.98973299999999997 -->

**Pregunta**

¿Cuál fue el saldo neto del elemento contable 6 en junio de 2026?

**SQL gold**

```sql
SELECT COALESCE(SUM(jed.debit), 0) - COALESCE(SUM(jed.credit), 0) AS saldo FROM journal_entry je JOIN journal_entry_detail jed ON jed.entry_id = je.id JOIN accounting_account aa ON aa.id = jed.account_id WHERE je.status = TRUE AND aa.code LIKE '6%' AND je.entry_date >= DATE '2026-06-01' AND je.entry_date < DATE '2026-07-01' LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "saldo": "0"
  }
]
```

**SQL generada**

```sql
SELECT COALESCE(SUM(jed.debit), 0) - COALESCE(SUM(jed.credit), 0) AS saldo FROM public.journal_entry_detail AS jed JOIN public.journal_entry AS je ON jed.entry_id = je.id JOIN public.accounting_account AS aa ON jed.account_id = aa.id WHERE (aa.code LIKE '6%' AND je.entry_date >= CAST('2026-06-01' AS DATE) AND je.entry_date < CAST('2026-07-01' AS DATE)) AND je.status = TRUE LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "saldo": "0"
  }
]
```

</details>

<details><summary>TEST-209 — EX=True, VES=1.00</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=1 -->

**Pregunta**

¿Cuánto sumaron el debe y el haber por tipo de cuenta en junio de 2026?

**SQL gold**

```sql
SELECT aa.type, SUM(jed.debit) AS total_debe, SUM(jed.credit) AS total_haber FROM journal_entry je JOIN journal_entry_detail jed ON jed.entry_id = je.id JOIN accounting_account aa ON aa.id = jed.account_id WHERE je.status = TRUE AND je.entry_date >= DATE '2026-06-01' AND je.entry_date < DATE '2026-07-01' GROUP BY aa.type ORDER BY aa.type LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "type": "Activo",
    "total_debe": "0.00",
    "total_haber": "100.00"
  },
  {
    "type": "Pasivo",
    "total_debe": "100.00",
    "total_haber": "0.00"
  }
]
```

**SQL generada**

```sql
SELECT aa.type AS tipo, COALESCE(SUM(jed.debit), 0) AS total_debe, COALESCE(SUM(jed.credit), 0) AS total_haber FROM public.journal_entry_detail AS jed JOIN public.journal_entry AS je ON jed.entry_id = je.id JOIN public.accounting_account AS aa ON jed.account_id = aa.id WHERE (je.entry_date >= CAST('2026-06-01' AS DATE) AND je.entry_date < CAST('2026-07-01' AS DATE)) AND je.status = TRUE GROUP BY aa.type LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "tipo": "Activo",
    "total_debe": "0.00",
    "total_haber": "100.00"
  },
  {
    "tipo": "Pasivo",
    "total_debe": "100.00",
    "total_haber": "0.00"
  }
]
```

</details>

<details><summary>TEST-210 — EX=True, VES=0.94</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=0.93500399999999995 -->

**Pregunta**

¿Cuántos periodos contables con estado abierto estuvieron vigentes en algún momento de junio de 2026?

**SQL gold**

```sql
SELECT COUNT(*) AS total FROM accounting_period ap WHERE ap.status = 'OPEN' AND ap.start_date < DATE '2026-07-01' AND ap.end_date >= DATE '2026-06-01' LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "total": 1
  }
]
```

**SQL generada**

```sql
SELECT COUNT(*) AS periodos_abiertos FROM public.accounting_period AS ap WHERE ap.status = 'OPEN' AND ap.start_date < CAST('2026-07-01' AS DATE) AND ap.end_date >= CAST('2026-06-01' AS DATE) LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "periodos_abiertos": "1"
  }
]
```

</details>

<details><summary>TEST-211 — EX=True, VES=0.99</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=0.99310299999999996 -->

**Pregunta**

¿Cuál fue el importe total de los comprobantes emitidos en julio de 2026?

**SQL gold**

```sql
SELECT COALESCE(SUM(si.total_amount), 0) AS total FROM sales_invoice si WHERE si.status = 'Issued' AND si.issued_at >= DATE '2026-07-01' AND si.issued_at < DATE '2026-08-01' LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "total": "165.00"
  }
]
```

**SQL generada**

```sql
SELECT COALESCE(SUM(si.total_amount), 0) AS total_importe FROM public.sales_invoice AS si WHERE si.issued_at >= CAST('2026-07-01' AS DATE) AND si.issued_at < CAST('2026-08-01' AS DATE) LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "total_importe": "165.00"
  }
]
```

</details>

<details><summary>TEST-212 — EX=True, VES=1.00</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=1 -->

**Pregunta**

¿Cuánto se facturó por cada tipo de comprobante en julio de 2026?

**SQL gold**

```sql
SELECT si.voucher_type, SUM(si.total_amount) AS total FROM sales_invoice si WHERE si.status = 'Issued' AND si.issued_at >= DATE '2026-07-01' AND si.issued_at < DATE '2026-08-01' GROUP BY si.voucher_type ORDER BY total DESC LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "voucher_type": "Boleta",
    "total": "110.00"
  },
  {
    "voucher_type": "Factura",
    "total": "55.00"
  }
]
```

**SQL generada**

```sql
SELECT si.voucher_type AS tipo_comprobante, SUM(si.total_amount) AS total_facturado FROM public.sales_invoice AS si WHERE si.issued_at >= CAST('2026-07-01' AS DATE) AND si.issued_at < CAST('2026-08-01' AS DATE) GROUP BY si.voucher_type LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "tipo_comprobante": "Boleta",
    "total_facturado": "110.00"
  },
  {
    "tipo_comprobante": "Factura",
    "total_facturado": "55.00"
  }
]
```

</details>

<details><summary>TEST-213 — EX=True, VES=0.99</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=0.98904300000000001 -->

**Pregunta**

¿Cuánto se cobró por cada medio de pago en julio de 2026?

**SQL gold**

```sql
SELECT pt.name AS medio, SUM(sp.amount) AS total FROM sales_payment sp JOIN payment_type pt ON pt.id = sp.payment_type_id WHERE sp.paid_at >= DATE '2026-07-01' AND sp.paid_at < DATE '2026-08-01' GROUP BY pt.id, pt.name ORDER BY total DESC LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "medio": "Tarjeta",
    "total": "95.00"
  },
  {
    "medio": "Efectivo",
    "total": "70.00"
  }
]
```

**SQL generada**

```sql
SELECT pt.name AS medio_pago, COALESCE(SUM(sp.amount), 0) AS total_cobrado FROM public.sales_payment AS sp JOIN public.payment_type AS pt ON sp.payment_type_id = pt.id WHERE sp.paid_at >= CAST('2026-07-01 00:00:00' AS TIMESTAMP) AND sp.paid_at < CAST('2026-08-01 00:00:00' AS TIMESTAMP) GROUP BY pt.name ORDER BY total_cobrado DESC LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "medio_pago": "Tarjeta",
    "total_cobrado": "95.00"
  },
  {
    "medio_pago": "Efectivo",
    "total_cobrado": "70.00"
  }
]
```

</details>

<details><summary>TEST-214 — EX=True, VES=1.00</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=1 -->

**Pregunta**

¿Cuántos pedidos cerrados para llevar hubo en julio de 2026?

**SQL gold**

```sql
SELECT COUNT(*) AS total FROM sales_order so WHERE so.order_type = 'Llevar' AND so.status = 'Closed' AND so.ordered_at >= DATE '2026-07-01' AND so.ordered_at < DATE '2026-08-01' LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "total": 1
  }
]
```

**SQL generada**

```sql
SELECT COUNT(*) AS total_pedidos FROM public.sales_order AS so WHERE so.order_type = 'Llevar' AND so.status = 'Closed' AND so.ordered_at >= CAST('2026-07-01 00:00:00' AS TIMESTAMP) AND so.ordered_at < CAST('2026-08-01 00:00:00' AS TIMESTAMP) LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "total_pedidos": "1"
  }
]
```

</details>

<details><summary>TEST-215 — EX=True, VES=0.95</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=0.94601500000000005 -->

**Pregunta**

¿Qué productos vendieron más unidades en pedidos cerrados durante julio de 2026?

**SQL gold**

```sql
SELECT p.name, SUM(oi.quantity) AS unidades FROM sales_order so JOIN order_item oi ON oi.order_id = so.id JOIN product p ON p.id = oi.product_id WHERE so.status = 'Closed' AND p.sellable = TRUE AND so.ordered_at >= DATE '2026-07-01' AND so.ordered_at < DATE '2026-08-01' GROUP BY p.id, p.name ORDER BY unidades DESC LIMIT 5
```

**Respuesta SQL gold**

```json
[
  {
    "name": "Pollo a la brasa de prueba",
    "unidades": 3
  }
]
```

**SQL generada**

```sql
SELECT p.name AS producto, SUM(oi.quantity) AS total_unidades FROM public.sales_order AS so JOIN public.order_item AS oi ON oi.order_id = so.id JOIN public.product AS p ON p.id = oi.product_id WHERE so.status = 'Closed' AND so.ordered_at >= CAST('2026-07-01' AS DATE) AND so.ordered_at < CAST('2026-08-01' AS DATE) GROUP BY p.name ORDER BY total_unidades DESC LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "producto": "Pollo a la brasa de prueba",
    "total_unidades": "3"
  }
]
```

</details>

<details><summary>TEST-216 — EX=True, VES=1.00</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=1 -->

**Pregunta**

¿Cuál fue el total vendido por canal de pedido en julio de 2026?

**SQL gold**

```sql
SELECT so.order_type, SUM(oi.subtotal) AS total FROM sales_order so JOIN order_item oi ON oi.order_id = so.id WHERE so.status = 'Closed' AND so.ordered_at >= DATE '2026-07-01' AND so.ordered_at < DATE '2026-08-01' GROUP BY so.order_type ORDER BY total DESC LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "order_type": "Mesa",
    "total": "110.00"
  },
  {
    "order_type": "Llevar",
    "total": "55.00"
  }
]
```

**SQL generada**

```sql
SELECT so.order_type AS canal, COALESCE(SUM(si.total_amount), 0) AS total_vendido FROM public.sales_invoice AS si JOIN public.sales_order AS so ON si.order_id = so.id WHERE si.issued_at >= CAST('2026-07-01' AS DATE) AND si.issued_at < CAST('2026-08-01' AS DATE) GROUP BY so.order_type LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "canal": "Llevar",
    "total_vendido": "55.00"
  },
  {
    "canal": "Mesa",
    "total_vendido": "110.00"
  }
]
```

</details>

<details><summary>TEST-217 — EX=True, VES=1.00</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=1 -->

**Pregunta**

¿Cuántos pedidos cerrados se atendieron en cada mesa durante julio de 2026?

**SQL gold**

```sql
SELECT dt.number AS mesa, COUNT(DISTINCT so.id) AS pedidos FROM sales_order so JOIN order_table ot ON ot.order_id = so.id JOIN dining_table dt ON dt.id = ot.table_id WHERE so.status = 'Closed' AND so.order_type = 'Mesa' AND so.ordered_at >= DATE '2026-07-01' AND so.ordered_at < DATE '2026-08-01' GROUP BY dt.id, dt.number ORDER BY dt.number LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "mesa": 99,
    "pedidos": 1
  }
]
```

**SQL generada**

```sql
SELECT dt.number AS mesa, COUNT(*) AS pedidos_cerrados FROM public.sales_order AS so JOIN public.order_table AS ot ON ot.order_id = so.id JOIN public.dining_table AS dt ON dt.id = ot.table_id WHERE so.status = 'Closed' AND so.ordered_at >= CAST('2026-07-01' AS DATE) AND so.ordered_at < CAST('2026-08-01' AS DATE) GROUP BY dt.number ORDER BY mesa LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "mesa": "99",
    "pedidos_cerrados": "1"
  }
]
```

</details>

<details><summary>TEST-218 — EX=False, VES=0.00</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=false ves=0 -->

**Pregunta**

¿Cuál fue el total de facturas de compra activas en julio de 2026?

**SQL gold**

```sql
SELECT COALESCE(SUM(pi.total_amount), 0) AS total FROM purchase_invoice pi WHERE pi.active = TRUE AND pi.issued_at >= DATE '2026-07-01' AND pi.issued_at < DATE '2026-08-01' LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "total": "236.00"
  }
]
```

**SQL generada**

```sql
SELECT COUNT(*) AS total_facturas FROM public.purchase_invoice AS pi WHERE pi.active = TRUE AND pi.issued_at >= CAST('2026-07-01' AS DATE) AND pi.issued_at < CAST('2026-08-01' AS DATE) LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "total_facturas": "1"
  }
]
```

</details>

<details><summary>TEST-219 — EX=True, VES=1.00</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=1 -->

**Pregunta**

¿Cuánto se compró a cada proveedor en julio de 2026?

**SQL gold**

```sql
SELECT s.business_name AS proveedor, SUM(pi.total_amount) AS total FROM purchase_invoice pi JOIN supplier s ON s.id = pi.supplier_id WHERE pi.active = TRUE AND pi.issued_at >= DATE '2026-07-01' AND pi.issued_at < DATE '2026-08-01' GROUP BY s.id, s.business_name ORDER BY total DESC LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "proveedor": "Avícola Buen Sabor de Prueba",
    "total": "236.00"
  }
]
```

**SQL generada**

```sql
SELECT s.business_name AS proveedor, COALESCE(SUM(pi.total_amount), 0) AS total_comprado FROM public.purchase_invoice AS pi JOIN public.supplier AS s ON pi.supplier_id = s.id WHERE pi.issued_at >= CAST('2026-07-01' AS DATE) AND pi.issued_at < CAST('2026-08-01' AS DATE) AND pi.active = TRUE GROUP BY s.business_name ORDER BY total_comprado DESC LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "proveedor": "Avícola Buen Sabor de Prueba",
    "total_comprado": "236.00"
  }
]
```

</details>

<details><summary>TEST-220 — EX=True, VES=1.00</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=1 -->

**Pregunta**

¿Cuánto se pagó por cada medio de pago a proveedores en julio de 2026?

**SQL gold**

```sql
SELECT pt.name AS medio, SUM(pp.amount) AS total FROM purchase_payment pp JOIN payment_type pt ON pt.id = pp.payment_type_id WHERE pp.paid_at >= DATE '2026-07-01' AND pp.paid_at < DATE '2026-08-01' GROUP BY pt.id, pt.name ORDER BY total DESC LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "medio": "Efectivo",
    "total": "100.00"
  }
]
```

**SQL generada**

```sql
SELECT pt.name AS medio_pago, SUM(pp.amount) AS total_pagado FROM public.purchase_payment AS pp JOIN public.purchase_invoice AS pi ON pp.purchase_invoice_id = pi.id JOIN public.payment_type AS pt ON pp.payment_type_id = pt.id WHERE pi.issued_at >= CAST('2026-07-01' AS DATE) AND pi.issued_at < CAST('2026-08-01' AS DATE) GROUP BY pt.name LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "medio_pago": "Efectivo",
    "total_pagado": "100.00"
  }
]
```

</details>

<details><summary>TEST-221 — EX=True, VES=0.99</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=0.98892199999999997 -->

**Pregunta**

¿Cuánto se gastó por categoría en compras informales durante julio de 2026?

**SQL gold**

```sql
SELECT ip.expense_category, SUM(ip.amount_paid) AS total FROM informal_purchase ip WHERE ip.annulled = FALSE AND ip.date >= DATE '2026-07-01' AND ip.date < DATE '2026-08-01' GROUP BY ip.expense_category ORDER BY total DESC LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "expense_category": "CleaningSupplies",
    "total": "38.00"
  }
]
```

**SQL generada**

```sql
SELECT ip.expense_category AS expense_category, COALESCE(SUM(ip.amount_paid), 0) AS total_gasto FROM public.informal_purchase AS ip WHERE ip.annulled = FALSE AND ip.date >= CAST('2026-07-01' AS DATE) AND ip.date < CAST('2026-08-01' AS DATE) GROUP BY ip.expense_category LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "expense_category": "CleaningSupplies",
    "total_gasto": "38.00"
  }
]
```

</details>

<details><summary>TEST-222 — EX=True, VES=1.00</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=1 -->

**Pregunta**

¿Cuántas órdenes de compra hubo por estado en julio de 2026?

**SQL gold**

```sql
SELECT po.status, COUNT(*) AS total FROM purchase_order po WHERE po.issued_at >= DATE '2026-07-01' AND po.issued_at < DATE '2026-08-01' GROUP BY po.status ORDER BY total DESC LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "status": "Pending",
    "total": 1
  },
  {
    "status": "FullyReceived",
    "total": 1
  }
]
```

**SQL generada**

```sql
SELECT po.status AS status, COUNT(*) AS total FROM public.purchase_order AS po WHERE po.issued_at >= CAST('2026-07-01' AS DATE) AND po.issued_at < CAST('2026-08-01' AS DATE) GROUP BY po.status LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "status": "Pending",
    "total": "1"
  },
  {
    "status": "FullyReceived",
    "total": "1"
  }
]
```

</details>

<details><summary>TEST-223 — EX=True, VES=0.98</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=0.97901499999999997 -->

**Pregunta**

¿Cuántas unidades recibidas hubo por producto en órdenes de compra de julio de 2026?

**SQL gold**

```sql
SELECT p.name, SUM(poi.quantity_received) AS unidades FROM purchase_order po JOIN purchase_order_item poi ON poi.purchase_order_id = po.id JOIN product p ON p.id = poi.product_id WHERE po.issued_at >= DATE '2026-07-01' AND po.issued_at < DATE '2026-08-01' GROUP BY p.id, p.name ORDER BY unidades DESC LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "name": "Pollo entero de prueba",
    "unidades": "20.00"
  }
]
```

**SQL generada**

```sql
SELECT p.name AS producto, COALESCE(SUM(poi.quantity_received), 0) AS unidades_recibidas FROM public.purchase_order_item AS poi JOIN public.purchase_order AS po ON poi.purchase_order_id = po.id JOIN public.product AS p ON poi.product_id = p.id WHERE po.issued_at >= CAST('2026-07-01' AS DATE) AND po.issued_at < CAST('2026-08-01' AS DATE) GROUP BY p.name ORDER BY unidades_recibidas DESC LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "producto": "Pollo entero de prueba",
    "unidades_recibidas": "20.00"
  }
]
```

</details>

<details><summary>TEST-224 — EX=False, VES=0.00</summary>

<!-- sql-agent-case exact=false succeeded=false accuracy=false ves=0 -->

**Pregunta**

¿Qué facturas de compra activas tienen saldo pendiente en julio de 2026? Indica el proveedor, la serie, el número y el saldo pendiente de cada factura.

**SQL gold**

```sql
SELECT s.business_name AS proveedor, pi.series, pi.number, pi.total_amount - COALESCE(SUM(pp.amount), 0) AS saldo_pendiente FROM purchase_invoice pi JOIN supplier s ON s.id = pi.supplier_id LEFT JOIN purchase_payment pp ON pp.purchase_invoice_id = pi.id WHERE pi.active = TRUE AND pi.issued_at >= DATE '2026-07-01' AND pi.issued_at < DATE '2026-08-01' GROUP BY s.id, s.business_name, pi.id, pi.series, pi.number, pi.total_amount HAVING pi.total_amount - COALESCE(SUM(pp.amount), 0) > 0 ORDER BY saldo_pendiente DESC LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "proveedor": "Avícola Buen Sabor de Prueba",
    "series": "F026",
    "number": 990007,
    "saldo_pendiente": "136.00"
  }
]
```

**SQL generada**

```sql
[SIN SQL]
```

**Respuesta SQL generada**

```json
[NO EJECUTADA]
```

</details>

<details><summary>TEST-225 — EX=True, VES=0.99</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=0.99250099999999997 -->

**Pregunta**

¿Cuál fue el total de egresos de caja en julio de 2026?

**SQL gold**

```sql
SELECT COALESCE(SUM(cm.amount), 0) AS total FROM cash_movement cm WHERE cm.type = 'EXPENSE' AND cm.created_at >= DATE '2026-07-01' AND cm.created_at < DATE '2026-08-01' LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "total": "45.00"
  }
]
```

**SQL generada**

```sql
SELECT COALESCE(SUM(cm.amount), 0) AS total_egresos_julio_2026 FROM public.cash_movement AS cm WHERE cm.type = 'EXPENSE' AND cm.created_at >= CAST('2026-07-01' AS DATE) AND cm.created_at < CAST('2026-08-01' AS DATE) LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "total_egresos_julio_2026": "45.00"
  }
]
```

</details>

<details><summary>TEST-226 — EX=False, VES=0.00</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=false ves=0 -->

**Pregunta**

¿Cuál fue el total de ingresos registrados en caja en julio de 2026?

**SQL gold**

```sql
SELECT COALESCE(SUM(cm.amount), 0) AS total FROM cash_movement cm WHERE cm.type = 'INCOME' AND cm.created_at >= DATE '2026-07-01' AND cm.created_at < DATE '2026-08-01' LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "total": "120.00"
  }
]
```

**SQL generada**

```sql
SELECT COALESCE(SUM(cs.total_sales), 0) AS total_ingresos FROM public.cash_session AS cs WHERE cs.closed_at >= CAST('2026-07-01' AS DATE) AND cs.closed_at < CAST('2026-08-01' AS DATE) LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "total_ingresos": "1270.00"
  }
]
```

</details>

<details><summary>TEST-227 — EX=True, VES=1.00</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=1 -->

**Pregunta**

¿Cuántas sesiones cerradas tuvo cada caja durante julio de 2026?

**SQL gold**

```sql
SELECT cr.name AS caja, COUNT(*) AS sesiones FROM cash_session cs JOIN cash_register cr ON cr.id = cs.cash_register_id WHERE cs.status = 'CLOSED' AND cs.closed_at >= DATE '2026-07-01' AND cs.closed_at < DATE '2026-08-01' GROUP BY cr.id, cr.name ORDER BY sesiones DESC LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "caja": "Caja de Prueba",
    "sesiones": 1
  }
]
```

**SQL generada**

```sql
SELECT cr.name AS caja, COUNT(*) AS sesiones_cerradas FROM public.cash_session AS cs JOIN public.cash_register AS cr ON cs.cash_register_id = cr.id WHERE cs.status = 'CLOSED' AND cs.closed_at >= CAST('2026-07-01' AS DATE) AND cs.closed_at < CAST('2026-08-01' AS DATE) GROUP BY cr.name ORDER BY caja LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "caja": "Caja de Prueba",
    "sesiones_cerradas": "1"
  }
]
```

</details>

<details><summary>TEST-228 — EX=True, VES=0.98</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=0.97571600000000003 -->

**Pregunta**

¿Cuánto se registró en ventas en efectivo y otros medios, desglosado por caja, en las sesiones cerradas durante julio de 2026?

**SQL gold**

```sql
SELECT cr.name AS caja, SUM(cs.sales_cash) AS ventas_efectivo, SUM(cs.sales_other) AS ventas_otros FROM cash_session cs JOIN cash_register cr ON cr.id = cs.cash_register_id WHERE cs.status = 'CLOSED' AND cs.closed_at >= DATE '2026-07-01' AND cs.closed_at < DATE '2026-08-01' GROUP BY cr.id, cr.name ORDER BY caja LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "caja": "Caja de Prueba",
    "ventas_efectivo": "850.00",
    "ventas_otros": "420.00"
  }
]
```

**SQL generada**

```sql
SELECT cr.name AS caja, COALESCE(SUM(cs.sales_cash), 0) AS total_efectivo, COALESCE(SUM(cs.sales_other), 0) AS total_otros FROM public.cash_session AS cs JOIN public.cash_register AS cr ON cs.cash_register_id = cr.id WHERE cs.status = 'CLOSED' AND cs.closed_at >= CAST('2026-07-01' AS DATE) AND cs.closed_at < CAST('2026-08-01' AS DATE) GROUP BY cr.name ORDER BY caja LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "caja": "Caja de Prueba",
    "total_efectivo": "850.00",
    "total_otros": "420.00"
  }
]
```

</details>

<details><summary>TEST-229 — EX=True, VES=1.00</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=1 -->

**Pregunta**

¿Cuál fue la suma de las diferencias de cierre de las sesiones cerradas en julio de 2026?

**SQL gold**

```sql
SELECT COALESCE(SUM(cs.difference), 0) AS diferencia FROM cash_session cs WHERE cs.status = 'CLOSED' AND cs.closed_at >= DATE '2026-07-01' AND cs.closed_at < DATE '2026-08-01' LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "diferencia": "-5.00"
  }
]
```

**SQL generada**

```sql
SELECT COALESCE(SUM(cs.difference), 0) AS suma_diferencias FROM public.cash_session AS cs WHERE cs.status = 'CLOSED' AND cs.closed_at >= CAST('2026-07-01' AS DATE) AND cs.closed_at < CAST('2026-08-01' AS DATE) LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "suma_diferencias": "-5.00"
  }
]
```

</details>

<details><summary>TEST-230 — EX=False, VES=0.00</summary>

<!-- sql-agent-case exact=false succeeded=false accuracy=false ves=0 -->

**Pregunta**

¿Cuánto dinero se movió por tipo de movimiento de caja en julio de 2026?

**SQL gold**

```sql
SELECT cm.type, SUM(cm.amount) AS total FROM cash_movement cm WHERE cm.created_at >= DATE '2026-07-01' AND cm.created_at < DATE '2026-08-01' GROUP BY cm.type ORDER BY total DESC LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "type": "INCOME",
    "total": "120.00"
  },
  {
    "type": "EXPENSE",
    "total": "45.00"
  }
]
```

**SQL generada**

```sql
[SIN SQL]
```

**Respuesta SQL generada**

```json
[NO EJECUTADA]
```

</details>

<details><summary>TEST-231 — EX=True, VES=1.00</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=1 -->

**Pregunta**

¿Cuál fue el importe de los egresos manuales de caja, desglosado por caja registradora, en julio de 2026?

**SQL gold**

```sql
SELECT cr.name AS caja, SUM(cm.amount) AS egresos FROM cash_movement cm JOIN cash_session cs ON cs.id = cm.session_id JOIN cash_register cr ON cr.id = cs.cash_register_id WHERE cm.type = 'EXPENSE' AND cm.created_at >= DATE '2026-07-01' AND cm.created_at < DATE '2026-08-01' GROUP BY cr.id, cr.name ORDER BY egresos DESC LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "caja": "Caja de Prueba",
    "egresos": "45.00"
  }
]
```

**SQL generada**

```sql
SELECT cr.name AS caja_registradora, COALESCE(SUM(cm.amount), 0) AS total_egresos FROM public.cash_movement AS cm JOIN public.cash_session AS cs ON cm.session_id = cs.id JOIN public.cash_register AS cr ON cs.cash_register_id = cr.id WHERE cm.type = 'EXPENSE' AND cs.closed_at >= CAST('2026-07-01' AS DATE) AND cs.closed_at < CAST('2026-08-01' AS DATE) GROUP BY cr.name ORDER BY caja_registradora LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "caja_registradora": "Caja de Prueba",
    "total_egresos": "45.00"
  }
]
```

</details>

<details><summary>TEST-232 — EX=True, VES=1.00</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=1 -->

**Pregunta**

¿Cuántos movimientos y qué cantidad hubo por tipo de movimiento de inventario en julio de 2026?

**SQL gold**

```sql
SELECT im.movement_type, COUNT(*) AS movimientos, SUM(im.quantity) AS cantidad FROM inventory_movement im WHERE im.moved_at >= DATE '2026-07-01' AND im.moved_at < DATE '2026-08-01' GROUP BY im.movement_type ORDER BY movimientos DESC LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "movement_type": "Purchase",
    "movimientos": 1,
    "cantidad": "20.00"
  },
  {
    "movement_type": "Sale",
    "movimientos": 1,
    "cantidad": "2.00"
  },
  {
    "movement_type": "Shrinkage",
    "movimientos": 1,
    "cantidad": "1.00"
  },
  {
    "movement_type": "Adjustment",
    "movimientos": 1,
    "cantidad": "3.00"
  }
]
```

**SQL generada**

```sql
SELECT im.movement_type AS tipo_movimiento, COUNT(*) AS cantidad_movimientos, COALESCE(SUM(im.quantity), 0) AS total_cantidad FROM public.inventory_movement AS im WHERE im.moved_at >= CAST('2026-07-01' AS DATE) AND im.moved_at < CAST('2026-08-01' AS DATE) GROUP BY im.movement_type LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "tipo_movimiento": "Purchase",
    "cantidad_movimientos": "1",
    "total_cantidad": "20.00"
  },
  {
    "tipo_movimiento": "Sale",
    "cantidad_movimientos": "1",
    "total_cantidad": "2.00"
  },
  {
    "tipo_movimiento": "Shrinkage",
    "cantidad_movimientos": "1",
    "total_cantidad": "1.00"
  },
  {
    "tipo_movimiento": "Adjustment",
    "cantidad_movimientos": "1",
    "total_cantidad": "3.00"
  }
]
```

</details>

<details><summary>TEST-233 — EX=True, VES=1.00</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=1 -->

**Pregunta**

¿Qué productos tuvieron salidas por venta y cuántas unidades en julio de 2026?

**SQL gold**

```sql
SELECT p.name, SUM(im.quantity) AS cantidad FROM inventory_movement im JOIN product p ON p.id = im.product_id WHERE im.movement_type = 'Sale' AND im.moved_at >= DATE '2026-07-01' AND im.moved_at < DATE '2026-08-01' GROUP BY p.id, p.name ORDER BY cantidad DESC LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "name": "Pollo a la brasa de prueba",
    "cantidad": "2.00"
  }
]
```

**SQL generada**

```sql
SELECT p.name AS producto, SUM(im.quantity) AS unidades FROM public.inventory_movement AS im JOIN public.product AS p ON im.product_id = p.id WHERE im.movement_type = 'Sale' AND im.moved_at >= CAST('2026-07-01' AS DATE) AND im.moved_at < CAST('2026-08-01' AS DATE) GROUP BY p.id, p.name LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "producto": "Pollo a la brasa de prueba",
    "unidades": "2.00"
  }
]
```

</details>

<details><summary>TEST-234 — EX=True, VES=0.99</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=0.98833300000000002 -->

**Pregunta**

¿Qué productos tuvieron mermas y qué cantidad en julio de 2026?

**SQL gold**

```sql
SELECT p.name, SUM(im.quantity) AS cantidad FROM inventory_movement im JOIN product p ON p.id = im.product_id WHERE im.movement_type = 'Shrinkage' AND im.moved_at >= DATE '2026-07-01' AND im.moved_at < DATE '2026-08-01' GROUP BY p.id, p.name ORDER BY cantidad DESC LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "name": "Pollo entero de prueba",
    "cantidad": "1.00"
  }
]
```

**SQL generada**

```sql
SELECT p.name AS producto, SUM(im.quantity) AS cantidad FROM public.inventory_movement AS im JOIN public.product AS p ON im.product_id = p.id WHERE im.movement_type = 'Shrinkage' AND im.moved_at >= CAST('2026-07-01 00:00:00' AS TIMESTAMP) AND im.moved_at < CAST('2026-08-01 00:00:00' AS TIMESTAMP) GROUP BY p.name LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "producto": "Pollo entero de prueba",
    "cantidad": "1.00"
  }
]
```

</details>

<details><summary>TEST-235 — EX=True, VES=0.97</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=0.97308099999999997 -->

**Pregunta**

¿Qué insumos ingresaron por compras y en qué cantidad durante julio de 2026?

**SQL gold**

```sql
SELECT p.name, SUM(im.quantity) AS cantidad FROM inventory_movement im JOIN product p ON p.id = im.product_id WHERE im.movement_type = 'Purchase' AND im.moved_at >= DATE '2026-07-01' AND im.moved_at < DATE '2026-08-01' GROUP BY p.id, p.name ORDER BY cantidad DESC LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "name": "Pollo entero de prueba",
    "cantidad": "20.00"
  }
]
```

**SQL generada**

```sql
SELECT p.name AS producto, SUM(im.quantity) AS cantidad_ingresada FROM public.inventory_movement AS im JOIN public.product AS p ON im.product_id = p.id WHERE im.movement_type = 'Purchase' AND im.moved_at >= CAST('2026-07-01' AS DATE) AND im.moved_at < CAST('2026-08-01' AS DATE) GROUP BY p.name LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "producto": "Pollo entero de prueba",
    "cantidad_ingresada": "20.00"
  }
]
```

</details>

<details><summary>TEST-236 — EX=True, VES=0.97</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=0.96925099999999997 -->

**Pregunta**

¿Cuántas transformaciones no anuladas hubo en julio de 2026?

**SQL gold**

```sql
SELECT COUNT(*) AS total FROM transformation t WHERE t.annulled = FALSE AND t.date >= DATE '2026-07-01' AND t.date < DATE '2026-08-01' LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "total": 1
  }
]
```

**SQL generada**

```sql
SELECT COUNT(*) AS total_transformaciones FROM public.transformation AS t WHERE t.annulled = FALSE AND t.date >= CAST('2026-07-01' AS DATE) AND t.date < CAST('2026-08-01' AS DATE) LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "total_transformaciones": "1"
  }
]
```

</details>

<details><summary>TEST-237 — EX=True, VES=1.00</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=1 -->

**Pregunta**

¿Qué cantidades de tipo Consumo y Producido hubo en transformaciones no anuladas durante julio de 2026?

**SQL gold**

```sql
SELECT ti.item_type, SUM(ti.quantity) AS cantidad FROM transformation t JOIN transformation_item ti ON ti.transformation_id = t.id WHERE t.annulled = FALSE AND t.date >= DATE '2026-07-01' AND t.date < DATE '2026-08-01' GROUP BY ti.item_type ORDER BY ti.item_type LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "item_type": "Consumo",
    "cantidad": "5.00"
  },
  {
    "item_type": "Producido",
    "cantidad": "2.00"
  }
]
```

**SQL generada**

```sql
SELECT ti.item_type AS item_type, SUM(ti.quantity) AS total_quantity FROM public.transformation_item AS ti JOIN public.transformation AS t ON ti.transformation_id = t.id WHERE t.annulled = FALSE AND t.date >= CAST('2026-07-01' AS DATE) AND t.date < CAST('2026-08-01' AS DATE) GROUP BY ti.item_type LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "item_type": "Consumo",
    "total_quantity": "5.00"
  },
  {
    "item_type": "Producido",
    "total_quantity": "2.00"
  }
]
```

</details>

<details><summary>TEST-238 — EX=True, VES=0.99</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=0.99036299999999999 -->

**Pregunta**

¿Qué productos tuvieron ajustes de inventario y en qué cantidad en julio de 2026?

**SQL gold**

```sql
SELECT p.name, SUM(im.quantity) AS cantidad FROM inventory_movement im JOIN product p ON p.id = im.product_id WHERE im.movement_type = 'Adjustment' AND im.moved_at >= DATE '2026-07-01' AND im.moved_at < DATE '2026-08-01' GROUP BY p.id, p.name ORDER BY cantidad DESC LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "name": "Pollo entero de prueba",
    "cantidad": "3.00"
  }
]
```

**SQL generada**

```sql
SELECT p.name AS producto, SUM(im.quantity) AS cantidad_ajustada FROM public.inventory_movement AS im JOIN public.product AS p ON im.product_id = p.id WHERE im.movement_type = 'Adjustment' AND im.moved_at >= CAST('2026-07-01' AS DATE) AND im.moved_at < CAST('2026-08-01' AS DATE) GROUP BY p.name ORDER BY cantidad_ajustada DESC LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "producto": "Pollo entero de prueba",
    "cantidad_ajustada": "3.00"
  }
]
```

</details>

<details><summary>TEST-239 — EX=True, VES=1.00</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=1 -->

**Pregunta**

¿Cuánto sumaron el debe y el haber de los asientos registrados en julio de 2026?

**SQL gold**

```sql
SELECT COALESCE(SUM(jed.debit), 0) AS total_debe, COALESCE(SUM(jed.credit), 0) AS total_haber FROM journal_entry je JOIN journal_entry_detail jed ON jed.entry_id = je.id WHERE je.status = TRUE AND je.entry_date >= DATE '2026-07-01' AND je.entry_date < DATE '2026-08-01' LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "total_debe": "100.00",
    "total_haber": "100.00"
  }
]
```

**SQL generada**

```sql
SELECT COALESCE(SUM(jed.debit), 0) AS total_debe, COALESCE(SUM(jed.credit), 0) AS total_haber FROM public.journal_entry AS je JOIN public.journal_entry_detail AS jed ON jed.entry_id = je.id WHERE (je.entry_date >= CAST('2026-07-01' AS DATE) AND je.entry_date < CAST('2026-08-01' AS DATE)) AND je.status = TRUE LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "total_debe": "100.00",
    "total_haber": "100.00"
  }
]
```

</details>

<details><summary>TEST-240 — EX=True, VES=0.97</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=0.97121599999999997 -->

**Pregunta**

¿Cuál fue el saldo neto por cuenta contable en julio de 2026?

**SQL gold**

```sql
SELECT aa.code, aa.name, SUM(jed.debit) - SUM(jed.credit) AS saldo FROM journal_entry je JOIN journal_entry_detail jed ON jed.entry_id = je.id JOIN accounting_account aa ON aa.id = jed.account_id WHERE je.status = TRUE AND je.entry_date >= DATE '2026-07-01' AND je.entry_date < DATE '2026-08-01' GROUP BY aa.id, aa.code, aa.name ORDER BY aa.code LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "code": "104",
    "name": "Bancos - Cuentas Corrientes",
    "saldo": "-100.00"
  },
  {
    "code": "421",
    "name": "Cuentas por Pagar Comerciales - Terceros",
    "saldo": "100.00"
  }
]
```

**SQL generada**

```sql
SELECT aa.code AS cuenta_codigo, aa.name AS cuenta_nombre, COALESCE(SUM(jed.debit), 0) - COALESCE(SUM(jed.credit), 0) AS saldo_neto FROM public.journal_entry AS je JOIN public.journal_entry_detail AS jed ON jed.entry_id = je.id JOIN public.accounting_account AS aa ON jed.account_id = aa.id WHERE (je.entry_date >= CAST('2026-07-01' AS DATE) AND je.entry_date < CAST('2026-08-01' AS DATE)) AND je.status = TRUE GROUP BY aa.code, aa.name ORDER BY cuenta_codigo LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "cuenta_codigo": "104",
    "cuenta_nombre": "Bancos - Cuentas Corrientes",
    "saldo_neto": "-100.00"
  },
  {
    "cuenta_codigo": "421",
    "cuenta_nombre": "Cuentas por Pagar Comerciales - Terceros",
    "saldo_neto": "100.00"
  }
]
```

</details>

<details><summary>TEST-241 — EX=True, VES=1.00</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=1 -->

**Pregunta**

¿Cuántos asientos registrados hubo por diario en julio de 2026?

**SQL gold**

```sql
SELECT je.book, COUNT(*) AS total FROM journal_entry je WHERE je.status = TRUE AND je.entry_date >= DATE '2026-07-01' AND je.entry_date < DATE '2026-08-01' GROUP BY je.book ORDER BY total DESC LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "book": "Diario",
    "total": 1
  }
]
```

**SQL generada**

```sql
SELECT je.book AS diario, COUNT(DISTINCT je.id) AS total_asientos FROM public.journal_entry AS je WHERE (je.entry_date >= CAST('2026-07-01' AS DATE) AND je.entry_date < CAST('2026-08-01' AS DATE)) AND je.status = TRUE GROUP BY je.book LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "diario": "Diario",
    "total_asientos": "1"
  }
]
```

</details>

<details><summary>TEST-242 — EX=True, VES=1.00</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=1 -->

**Pregunta**

¿Qué asientos registrados no cuadraron entre debe y haber en julio de 2026? Indica el código, la fecha, el total al debe y el total al haber de cada asiento.

**SQL gold**

```sql
SELECT je.code, je.entry_date, SUM(jed.debit) AS total_debe, SUM(jed.credit) AS total_haber FROM journal_entry je JOIN journal_entry_detail jed ON jed.entry_id = je.id WHERE je.status = TRUE AND je.entry_date >= DATE '2026-07-01' AND je.entry_date < DATE '2026-08-01' GROUP BY je.id, je.code, je.entry_date HAVING ABS(SUM(jed.debit) - SUM(jed.credit)) > 0.01 ORDER BY je.entry_date DESC LIMIT 50
```

**Respuesta SQL gold**

```json
[]
```

**SQL generada**

```sql
SELECT je.code AS codigo, je.entry_date AS fecha, COALESCE(SUM(jed.debit), 0) AS total_debe, COALESCE(SUM(jed.credit), 0) AS total_haber FROM public.journal_entry AS je JOIN public.journal_entry_detail AS jed ON jed.entry_id = je.id WHERE (je.entry_date >= CAST('2026-07-01' AS DATE) AND je.entry_date < CAST('2026-08-01' AS DATE)) AND je.status = TRUE GROUP BY je.id, je.code, je.entry_date HAVING ABS(COALESCE(SUM(jed.debit), 0) - COALESCE(SUM(jed.credit), 0)) > 0.01 LIMIT 50
```

**Respuesta SQL generada**

```json
[]
```

</details>

<details><summary>TEST-243 — EX=True, VES=1.00</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=1 -->

**Pregunta**

¿Cuál fue el saldo neto del elemento contable 7 en julio de 2026?

**SQL gold**

```sql
SELECT COALESCE(SUM(jed.debit), 0) - COALESCE(SUM(jed.credit), 0) AS saldo FROM journal_entry je JOIN journal_entry_detail jed ON jed.entry_id = je.id JOIN accounting_account aa ON aa.id = jed.account_id WHERE je.status = TRUE AND aa.code LIKE '7%' AND je.entry_date >= DATE '2026-07-01' AND je.entry_date < DATE '2026-08-01' LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "saldo": "0"
  }
]
```

**SQL generada**

```sql
SELECT COALESCE(SUM(jed.debit), 0) - COALESCE(SUM(jed.credit), 0) AS saldo_neto FROM public.journal_entry_detail AS jed JOIN public.journal_entry AS je ON jed.entry_id = je.id JOIN public.accounting_account AS aa ON jed.account_id = aa.id WHERE (aa.code LIKE '7%' AND je.entry_date >= CAST('2026-07-01' AS DATE) AND je.entry_date < CAST('2026-08-01' AS DATE)) AND je.status = TRUE LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "saldo_neto": "0"
  }
]
```

</details>

<details><summary>TEST-244 — EX=True, VES=0.98</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=0.98355899999999996 -->

**Pregunta**

¿Cuánto sumaron el debe y el haber por tipo de cuenta en julio de 2026?

**SQL gold**

```sql
SELECT aa.type, SUM(jed.debit) AS total_debe, SUM(jed.credit) AS total_haber FROM journal_entry je JOIN journal_entry_detail jed ON jed.entry_id = je.id JOIN accounting_account aa ON aa.id = jed.account_id WHERE je.status = TRUE AND je.entry_date >= DATE '2026-07-01' AND je.entry_date < DATE '2026-08-01' GROUP BY aa.type ORDER BY aa.type LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "type": "Activo",
    "total_debe": "0.00",
    "total_haber": "100.00"
  },
  {
    "type": "Pasivo",
    "total_debe": "100.00",
    "total_haber": "0.00"
  }
]
```

**SQL generada**

```sql
SELECT aa.type AS tipo, SUM(jed.debit) AS total_debe, SUM(jed.credit) AS total_haber FROM public.journal_entry_detail AS jed JOIN public.journal_entry AS je ON jed.entry_id = je.id JOIN public.accounting_account AS aa ON jed.account_id = aa.id WHERE (je.entry_date >= CAST('2026-07-01' AS DATE) AND je.entry_date < CAST('2026-08-01' AS DATE)) AND je.status = TRUE GROUP BY aa.type LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "tipo": "Activo",
    "total_debe": "0.00",
    "total_haber": "100.00"
  },
  {
    "tipo": "Pasivo",
    "total_debe": "100.00",
    "total_haber": "0.00"
  }
]
```

</details>

<details><summary>TEST-245 — EX=True, VES=0.98</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=0.98000799999999999 -->

**Pregunta**

¿Cuántos periodos contables con estado abierto estuvieron vigentes en algún momento de julio de 2026?

**SQL gold**

```sql
SELECT COUNT(*) AS total FROM accounting_period ap WHERE ap.status = 'OPEN' AND ap.start_date < DATE '2026-08-01' AND ap.end_date >= DATE '2026-07-01' LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "total": 1
  }
]
```

**SQL generada**

```sql
SELECT COUNT(*) AS periodos_abiertos FROM public.accounting_period AS ap WHERE ap.status = 'OPEN' AND ap.start_date < CAST('2026-08-01' AS DATE) AND ap.end_date >= CAST('2026-07-01' AS DATE) LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "periodos_abiertos": "1"
  }
]
```

</details>

<details><summary>TEST-246 — EX=True, VES=1.00</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=1 -->

**Pregunta**

¿Cuál fue el importe total de los comprobantes emitidos en agosto de 2026?

**SQL gold**

```sql
SELECT COALESCE(SUM(si.total_amount), 0) AS total FROM sales_invoice si WHERE si.status = 'Issued' AND si.issued_at >= DATE '2026-08-01' AND si.issued_at < DATE '2026-09-01' LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "total": "165.00"
  }
]
```

**SQL generada**

```sql
SELECT COALESCE(SUM(si.total_amount), 0) AS total_importe FROM public.sales_invoice AS si WHERE si.issued_at >= CAST('2026-08-01' AS DATE) AND si.issued_at < CAST('2026-09-01' AS DATE) LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "total_importe": "165.00"
  }
]
```

</details>

<details><summary>TEST-247 — EX=True, VES=1.00</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=1 -->

**Pregunta**

¿Cuánto se facturó por cada tipo de comprobante en agosto de 2026?

**SQL gold**

```sql
SELECT si.voucher_type, SUM(si.total_amount) AS total FROM sales_invoice si WHERE si.status = 'Issued' AND si.issued_at >= DATE '2026-08-01' AND si.issued_at < DATE '2026-09-01' GROUP BY si.voucher_type ORDER BY total DESC LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "voucher_type": "Boleta",
    "total": "110.00"
  },
  {
    "voucher_type": "Factura",
    "total": "55.00"
  }
]
```

**SQL generada**

```sql
SELECT si.voucher_type AS tipo_comprobante, SUM(si.total_amount) AS total_facturado FROM public.sales_invoice AS si WHERE si.issued_at >= CAST('2026-08-01' AS DATE) AND si.issued_at < CAST('2026-09-01' AS DATE) GROUP BY si.voucher_type LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "tipo_comprobante": "Boleta",
    "total_facturado": "110.00"
  },
  {
    "tipo_comprobante": "Factura",
    "total_facturado": "55.00"
  }
]
```

</details>

<details><summary>TEST-248 — EX=True, VES=0.98</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=0.97862800000000005 -->

**Pregunta**

¿Cuánto se cobró por cada medio de pago en agosto de 2026?

**SQL gold**

```sql
SELECT pt.name AS medio, SUM(sp.amount) AS total FROM sales_payment sp JOIN payment_type pt ON pt.id = sp.payment_type_id WHERE sp.paid_at >= DATE '2026-08-01' AND sp.paid_at < DATE '2026-09-01' GROUP BY pt.id, pt.name ORDER BY total DESC LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "medio": "Tarjeta",
    "total": "95.00"
  },
  {
    "medio": "Efectivo",
    "total": "70.00"
  }
]
```

**SQL generada**

```sql
SELECT pt.name AS medio_pago, COALESCE(SUM(sp.amount), 0) AS total_cobrado FROM public.sales_payment AS sp JOIN public.payment_type AS pt ON sp.payment_type_id = pt.id WHERE sp.paid_at >= CAST('2026-08-01 00:00:00' AS TIMESTAMP) AND sp.paid_at < CAST('2026-09-01 00:00:00' AS TIMESTAMP) GROUP BY pt.name ORDER BY total_cobrado DESC LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "medio_pago": "Tarjeta",
    "total_cobrado": "95.00"
  },
  {
    "medio_pago": "Efectivo",
    "total_cobrado": "70.00"
  }
]
```

</details>

<details><summary>TEST-249 — EX=True, VES=1.00</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=1 -->

**Pregunta**

¿Cuántos pedidos cerrados para llevar hubo en agosto de 2026?

**SQL gold**

```sql
SELECT COUNT(*) AS total FROM sales_order so WHERE so.order_type = 'Llevar' AND so.status = 'Closed' AND so.ordered_at >= DATE '2026-08-01' AND so.ordered_at < DATE '2026-09-01' LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "total": 1
  }
]
```

**SQL generada**

```sql
SELECT COUNT(*) AS total_pedidos FROM public.sales_order AS so WHERE so.order_type = 'Llevar' AND so.status = 'Closed' AND so.ordered_at >= CAST('2026-08-01 00:00:00' AS TIMESTAMP) AND so.ordered_at < CAST('2026-09-01 00:00:00' AS TIMESTAMP) LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "total_pedidos": "1"
  }
]
```

</details>

<details><summary>TEST-250 — EX=True, VES=0.94</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=0.93927899999999998 -->

**Pregunta**

¿Qué productos vendieron más unidades en pedidos cerrados durante agosto de 2026?

**SQL gold**

```sql
SELECT p.name, SUM(oi.quantity) AS unidades FROM sales_order so JOIN order_item oi ON oi.order_id = so.id JOIN product p ON p.id = oi.product_id WHERE so.status = 'Closed' AND p.sellable = TRUE AND so.ordered_at >= DATE '2026-08-01' AND so.ordered_at < DATE '2026-09-01' GROUP BY p.id, p.name ORDER BY unidades DESC LIMIT 5
```

**Respuesta SQL gold**

```json
[
  {
    "name": "Pollo a la brasa de prueba",
    "unidades": 3
  }
]
```

**SQL generada**

```sql
SELECT p.name AS producto, SUM(oi.quantity) AS unidades_vendidas FROM public.sales_order AS so JOIN public.order_item AS oi ON oi.order_id = so.id JOIN public.product AS p ON p.id = oi.product_id WHERE so.status = 'Closed' AND so.ordered_at >= CAST('2026-08-01' AS DATE) AND so.ordered_at < CAST('2026-09-01' AS DATE) GROUP BY p.name ORDER BY unidades_vendidas DESC LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "producto": "Pollo a la brasa de prueba",
    "unidades_vendidas": "3"
  }
]
```

</details>

<details><summary>TEST-251 — EX=True, VES=1.00</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=1 -->

**Pregunta**

¿Cuál fue el total vendido por canal de pedido en agosto de 2026?

**SQL gold**

```sql
SELECT so.order_type, SUM(oi.subtotal) AS total FROM sales_order so JOIN order_item oi ON oi.order_id = so.id WHERE so.status = 'Closed' AND so.ordered_at >= DATE '2026-08-01' AND so.ordered_at < DATE '2026-09-01' GROUP BY so.order_type ORDER BY total DESC LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "order_type": "Mesa",
    "total": "110.00"
  },
  {
    "order_type": "Llevar",
    "total": "55.00"
  }
]
```

**SQL generada**

```sql
SELECT so.order_type AS canal, COALESCE(SUM(si.total_amount), 0) AS total_vendido FROM public.sales_invoice AS si JOIN public.sales_order AS so ON si.order_id = so.id WHERE si.issued_at >= CAST('2026-08-01' AS DATE) AND si.issued_at < CAST('2026-09-01' AS DATE) GROUP BY so.order_type LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "canal": "Llevar",
    "total_vendido": "55.00"
  },
  {
    "canal": "Mesa",
    "total_vendido": "110.00"
  }
]
```

</details>

<details><summary>TEST-252 — EX=True, VES=0.98</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=0.98107599999999995 -->

**Pregunta**

¿Cuántos pedidos cerrados se atendieron en cada mesa durante agosto de 2026?

**SQL gold**

```sql
SELECT dt.number AS mesa, COUNT(DISTINCT so.id) AS pedidos FROM sales_order so JOIN order_table ot ON ot.order_id = so.id JOIN dining_table dt ON dt.id = ot.table_id WHERE so.status = 'Closed' AND so.order_type = 'Mesa' AND so.ordered_at >= DATE '2026-08-01' AND so.ordered_at < DATE '2026-09-01' GROUP BY dt.id, dt.number ORDER BY dt.number LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "mesa": 99,
    "pedidos": 1
  }
]
```

**SQL generada**

```sql
SELECT dt.number AS mesa, COUNT(DISTINCT so.id) AS pedidos_cerrados FROM public.sales_order AS so JOIN public.order_table AS ot ON ot.order_id = so.id JOIN public.dining_table AS dt ON dt.id = ot.table_id WHERE so.status = 'Closed' AND so.ordered_at >= CAST('2026-08-01' AS DATE) AND so.ordered_at < CAST('2026-09-01' AS DATE) GROUP BY dt.number ORDER BY mesa LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "mesa": "99",
    "pedidos_cerrados": "1"
  }
]
```

</details>

<details><summary>TEST-253 — EX=False, VES=0.00</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=false ves=0 -->

**Pregunta**

¿Cuál fue el total de facturas de compra activas en agosto de 2026?

**SQL gold**

```sql
SELECT COALESCE(SUM(pi.total_amount), 0) AS total FROM purchase_invoice pi WHERE pi.active = TRUE AND pi.issued_at >= DATE '2026-08-01' AND pi.issued_at < DATE '2026-09-01' LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "total": "236.00"
  }
]
```

**SQL generada**

```sql
SELECT COUNT(*) AS total_facturas FROM public.purchase_invoice AS pi WHERE pi.active = TRUE AND pi.issued_at >= CAST('2026-08-01' AS DATE) AND pi.issued_at < CAST('2026-09-01' AS DATE) LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "total_facturas": "1"
  }
]
```

</details>

<details><summary>TEST-254 — EX=True, VES=1.00</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=1 -->

**Pregunta**

¿Cuánto se compró a cada proveedor en agosto de 2026?

**SQL gold**

```sql
SELECT s.business_name AS proveedor, SUM(pi.total_amount) AS total FROM purchase_invoice pi JOIN supplier s ON s.id = pi.supplier_id WHERE pi.active = TRUE AND pi.issued_at >= DATE '2026-08-01' AND pi.issued_at < DATE '2026-09-01' GROUP BY s.id, s.business_name ORDER BY total DESC LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "proveedor": "Avícola Buen Sabor de Prueba",
    "total": "236.00"
  }
]
```

**SQL generada**

```sql
SELECT s.business_name AS proveedor, SUM(pi.total_amount) AS total_comprado FROM public.purchase_invoice AS pi JOIN public.supplier AS s ON pi.supplier_id = s.id WHERE pi.issued_at >= CAST('2026-08-01' AS DATE) AND pi.issued_at < CAST('2026-09-01' AS DATE) AND pi.active = TRUE GROUP BY s.business_name ORDER BY total_comprado DESC LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "proveedor": "Avícola Buen Sabor de Prueba",
    "total_comprado": "236.00"
  }
]
```

</details>

<details><summary>TEST-255 — EX=True, VES=1.00</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=1 -->

**Pregunta**

¿Cuánto se pagó por cada medio de pago a proveedores en agosto de 2026?

**SQL gold**

```sql
SELECT pt.name AS medio, SUM(pp.amount) AS total FROM purchase_payment pp JOIN payment_type pt ON pt.id = pp.payment_type_id WHERE pp.paid_at >= DATE '2026-08-01' AND pp.paid_at < DATE '2026-09-01' GROUP BY pt.id, pt.name ORDER BY total DESC LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "medio": "Efectivo",
    "total": "100.00"
  }
]
```

**SQL generada**

```sql
SELECT pt.name AS medio_pago, COALESCE(SUM(pp.amount), 0) AS total_pagado FROM public.purchase_payment AS pp JOIN public.purchase_invoice AS pi ON pp.purchase_invoice_id = pi.id JOIN public.payment_type AS pt ON pp.payment_type_id = pt.id WHERE pi.issued_at >= CAST('2026-08-01' AS DATE) AND pi.issued_at < CAST('2026-09-01' AS DATE) GROUP BY pt.name LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "medio_pago": "Efectivo",
    "total_pagado": "100.00"
  }
]
```

</details>

<details><summary>TEST-256 — EX=True, VES=0.99</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=0.98781600000000003 -->

**Pregunta**

¿Cuánto se gastó por categoría en compras informales durante agosto de 2026?

**SQL gold**

```sql
SELECT ip.expense_category, SUM(ip.amount_paid) AS total FROM informal_purchase ip WHERE ip.annulled = FALSE AND ip.date >= DATE '2026-08-01' AND ip.date < DATE '2026-09-01' GROUP BY ip.expense_category ORDER BY total DESC LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "expense_category": "CleaningSupplies",
    "total": "38.00"
  }
]
```

**SQL generada**

```sql
SELECT ip.expense_category AS expense_category, COALESCE(SUM(ip.amount_paid), 0) AS total_gasto FROM public.informal_purchase AS ip WHERE ip.annulled = FALSE AND ip.date >= CAST('2026-08-01' AS DATE) AND ip.date < CAST('2026-09-01' AS DATE) GROUP BY ip.expense_category LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "expense_category": "CleaningSupplies",
    "total_gasto": "38.00"
  }
]
```

</details>

<details><summary>TEST-257 — EX=True, VES=0.95</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=0.94868399999999997 -->

**Pregunta**

¿Cuántas órdenes de compra hubo por estado en agosto de 2026?

**SQL gold**

```sql
SELECT po.status, COUNT(*) AS total FROM purchase_order po WHERE po.issued_at >= DATE '2026-08-01' AND po.issued_at < DATE '2026-09-01' GROUP BY po.status ORDER BY total DESC LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "status": "Pending",
    "total": 1
  },
  {
    "status": "FullyReceived",
    "total": 1
  }
]
```

**SQL generada**

```sql
SELECT po.status AS estado, COUNT(*) AS total_ordenes FROM public.purchase_order AS po WHERE po.issued_at >= CAST('2026-08-01' AS DATE) AND po.issued_at < CAST('2026-09-01' AS DATE) GROUP BY po.status LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "estado": "Pending",
    "total_ordenes": "1"
  },
  {
    "estado": "FullyReceived",
    "total_ordenes": "1"
  }
]
```

</details>

<details><summary>TEST-258 — EX=True, VES=1.00</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=1 -->

**Pregunta**

¿Cuántas unidades recibidas hubo por producto en órdenes de compra de agosto de 2026?

**SQL gold**

```sql
SELECT p.name, SUM(poi.quantity_received) AS unidades FROM purchase_order po JOIN purchase_order_item poi ON poi.purchase_order_id = po.id JOIN product p ON p.id = poi.product_id WHERE po.issued_at >= DATE '2026-08-01' AND po.issued_at < DATE '2026-09-01' GROUP BY p.id, p.name ORDER BY unidades DESC LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "name": "Pollo entero de prueba",
    "unidades": "20.00"
  }
]
```

**SQL generada**

```sql
SELECT p.name AS producto, COALESCE(SUM(poi.quantity_received), 0) AS unidades_recibidas FROM public.purchase_order AS po JOIN public.purchase_order_item AS poi ON poi.purchase_order_id = po.id JOIN public.product AS p ON p.id = poi.product_id WHERE po.issued_at >= CAST('2026-08-01' AS DATE) AND po.issued_at < CAST('2026-09-01' AS DATE) GROUP BY p.name LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "producto": "Pollo entero de prueba",
    "unidades_recibidas": "20.00"
  }
]
```

</details>

<details><summary>TEST-259 — EX=False, VES=0.00</summary>

<!-- sql-agent-case exact=false succeeded=false accuracy=false ves=0 -->

**Pregunta**

¿Qué facturas de compra activas tienen saldo pendiente en agosto de 2026? Indica el proveedor, la serie, el número y el saldo pendiente de cada factura.

**SQL gold**

```sql
SELECT s.business_name AS proveedor, pi.series, pi.number, pi.total_amount - COALESCE(SUM(pp.amount), 0) AS saldo_pendiente FROM purchase_invoice pi JOIN supplier s ON s.id = pi.supplier_id LEFT JOIN purchase_payment pp ON pp.purchase_invoice_id = pi.id WHERE pi.active = TRUE AND pi.issued_at >= DATE '2026-08-01' AND pi.issued_at < DATE '2026-09-01' GROUP BY s.id, s.business_name, pi.id, pi.series, pi.number, pi.total_amount HAVING pi.total_amount - COALESCE(SUM(pp.amount), 0) > 0 ORDER BY saldo_pendiente DESC LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "proveedor": "Avícola Buen Sabor de Prueba",
    "series": "F026",
    "number": 990008,
    "saldo_pendiente": "136.00"
  }
]
```

**SQL generada**

```sql
[SIN SQL]
```

**Respuesta SQL generada**

```json
[NO EJECUTADA]
```

</details>

<details><summary>TEST-260 — EX=True, VES=0.97</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=0.97136699999999998 -->

**Pregunta**

¿Cuál fue el total de egresos de caja en agosto de 2026?

**SQL gold**

```sql
SELECT COALESCE(SUM(cm.amount), 0) AS total FROM cash_movement cm WHERE cm.type = 'EXPENSE' AND cm.created_at >= DATE '2026-08-01' AND cm.created_at < DATE '2026-09-01' LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "total": "45.00"
  }
]
```

**SQL generada**

```sql
SELECT COALESCE(SUM(cm.amount), 0) AS total_egresos_caja FROM public.cash_movement AS cm WHERE cm.type = 'EXPENSE' AND cm.created_at >= CAST('2026-08-01 00:00:00' AS TIMESTAMP) AND cm.created_at < CAST('2026-09-01 00:00:00' AS TIMESTAMP) LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "total_egresos_caja": "45.00"
  }
]
```

</details>

<details><summary>TEST-261 — EX=False, VES=0.00</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=false ves=0 -->

**Pregunta**

¿Cuál fue el total de ingresos registrados en caja en agosto de 2026?

**SQL gold**

```sql
SELECT COALESCE(SUM(cm.amount), 0) AS total FROM cash_movement cm WHERE cm.type = 'INCOME' AND cm.created_at >= DATE '2026-08-01' AND cm.created_at < DATE '2026-09-01' LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "total": "120.00"
  }
]
```

**SQL generada**

```sql
SELECT COALESCE(SUM(cs.sales_cash), 0) AS total_ingresos_caja FROM public.cash_session AS cs WHERE cs.closed_at >= CAST('2026-08-01' AS DATE) AND cs.closed_at < CAST('2026-09-01' AS DATE) LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "total_ingresos_caja": "850.00"
  }
]
```

</details>

<details><summary>TEST-262 — EX=True, VES=1.00</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=1 -->

**Pregunta**

¿Cuántas sesiones cerradas tuvo cada caja durante agosto de 2026?

**SQL gold**

```sql
SELECT cr.name AS caja, COUNT(*) AS sesiones FROM cash_session cs JOIN cash_register cr ON cr.id = cs.cash_register_id WHERE cs.status = 'CLOSED' AND cs.closed_at >= DATE '2026-08-01' AND cs.closed_at < DATE '2026-09-01' GROUP BY cr.id, cr.name ORDER BY sesiones DESC LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "caja": "Caja de Prueba",
    "sesiones": 1
  }
]
```

**SQL generada**

```sql
SELECT cr.name AS caja, COUNT(cs.id) AS sesiones_cerradas FROM public.cash_session AS cs JOIN public.cash_register AS cr ON cs.cash_register_id = cr.id WHERE cs.status = 'CLOSED' AND cs.closed_at >= CAST('2026-08-01' AS DATE) AND cs.closed_at < CAST('2026-09-01' AS DATE) GROUP BY cr.name ORDER BY caja LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "caja": "Caja de Prueba",
    "sesiones_cerradas": "1"
  }
]
```

</details>

<details><summary>TEST-263 — EX=True, VES=1.00</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=1 -->

**Pregunta**

¿Cuánto se registró en ventas en efectivo y otros medios, desglosado por caja, en las sesiones cerradas durante agosto de 2026?

**SQL gold**

```sql
SELECT cr.name AS caja, SUM(cs.sales_cash) AS ventas_efectivo, SUM(cs.sales_other) AS ventas_otros FROM cash_session cs JOIN cash_register cr ON cr.id = cs.cash_register_id WHERE cs.status = 'CLOSED' AND cs.closed_at >= DATE '2026-08-01' AND cs.closed_at < DATE '2026-09-01' GROUP BY cr.id, cr.name ORDER BY caja LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "caja": "Caja de Prueba",
    "ventas_efectivo": "850.00",
    "ventas_otros": "420.00"
  }
]
```

**SQL generada**

```sql
SELECT cr.name AS caja, COALESCE(SUM(cs.sales_cash), 0) AS total_efectivo, COALESCE(SUM(cs.sales_other), 0) AS total_otros FROM public.cash_session AS cs JOIN public.cash_register AS cr ON cs.cash_register_id = cr.id WHERE cs.status = 'CLOSED' AND cs.closed_at >= CAST('2026-08-01' AS DATE) AND cs.closed_at < CAST('2026-09-01' AS DATE) GROUP BY cr.name ORDER BY caja LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "caja": "Caja de Prueba",
    "total_efectivo": "850.00",
    "total_otros": "420.00"
  }
]
```

</details>

<details><summary>TEST-264 — EX=True, VES=0.97</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=0.97222500000000001 -->

**Pregunta**

¿Cuál fue la suma de las diferencias de cierre de las sesiones cerradas en agosto de 2026?

**SQL gold**

```sql
SELECT COALESCE(SUM(cs.difference), 0) AS diferencia FROM cash_session cs WHERE cs.status = 'CLOSED' AND cs.closed_at >= DATE '2026-08-01' AND cs.closed_at < DATE '2026-09-01' LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "diferencia": "-5.00"
  }
]
```

**SQL generada**

```sql
SELECT SUM(cs.difference) AS total_diferencia FROM public.cash_session AS cs WHERE cs.status = 'CLOSED' AND cs.closed_at >= CAST('2026-08-01' AS DATE) AND cs.closed_at < CAST('2026-09-01' AS DATE) LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "total_diferencia": "-5.00"
  }
]
```

</details>

<details><summary>TEST-265 — EX=True, VES=1.00</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=1 -->

**Pregunta**

¿Cuánto dinero se movió por tipo de movimiento de caja en agosto de 2026?

**SQL gold**

```sql
SELECT cm.type, SUM(cm.amount) AS total FROM cash_movement cm WHERE cm.created_at >= DATE '2026-08-01' AND cm.created_at < DATE '2026-09-01' GROUP BY cm.type ORDER BY total DESC LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "type": "INCOME",
    "total": "120.00"
  },
  {
    "type": "EXPENSE",
    "total": "45.00"
  }
]
```

**SQL generada**

```sql
SELECT cm.type AS tipo_movimiento, COALESCE(SUM(cm.amount), 0) AS total_movido FROM public.cash_movement AS cm JOIN public.cash_session AS cs ON cm.session_id = cs.id WHERE cm.created_at >= CAST('2026-08-01' AS DATE) AND cm.created_at < CAST('2026-09-01' AS DATE) GROUP BY cm.type LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "tipo_movimiento": "INCOME",
    "total_movido": "120.00"
  },
  {
    "tipo_movimiento": "EXPENSE",
    "total_movido": "45.00"
  }
]
```

</details>

<details><summary>TEST-266 — EX=True, VES=1.00</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=0.99766900000000003 -->

**Pregunta**

¿Cuál fue el importe de los egresos manuales de caja, desglosado por caja registradora, en agosto de 2026?

**SQL gold**

```sql
SELECT cr.name AS caja, SUM(cm.amount) AS egresos FROM cash_movement cm JOIN cash_session cs ON cs.id = cm.session_id JOIN cash_register cr ON cr.id = cs.cash_register_id WHERE cm.type = 'EXPENSE' AND cm.created_at >= DATE '2026-08-01' AND cm.created_at < DATE '2026-09-01' GROUP BY cr.id, cr.name ORDER BY egresos DESC LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "caja": "Caja de Prueba",
    "egresos": "45.00"
  }
]
```

**SQL generada**

```sql
SELECT cr.name AS caja_registradora, COALESCE(SUM(cm.amount), 0) AS total_egresos FROM public.cash_movement AS cm JOIN public.cash_session AS cs ON cm.session_id = cs.id JOIN public.cash_register AS cr ON cs.cash_register_id = cr.id WHERE cm.type = 'EXPENSE' AND cm.created_at >= CAST('2026-08-01' AS DATE) AND cm.created_at < CAST('2026-09-01' AS DATE) GROUP BY cr.name LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "caja_registradora": "Caja de Prueba",
    "total_egresos": "45.00"
  }
]
```

</details>

<details><summary>TEST-267 — EX=True, VES=1.00</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=1 -->

**Pregunta**

¿Cuántos movimientos y qué cantidad hubo por tipo de movimiento de inventario en agosto de 2026?

**SQL gold**

```sql
SELECT im.movement_type, COUNT(*) AS movimientos, SUM(im.quantity) AS cantidad FROM inventory_movement im WHERE im.moved_at >= DATE '2026-08-01' AND im.moved_at < DATE '2026-09-01' GROUP BY im.movement_type ORDER BY movimientos DESC LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "movement_type": "Purchase",
    "movimientos": 1,
    "cantidad": "20.00"
  },
  {
    "movement_type": "Sale",
    "movimientos": 1,
    "cantidad": "2.00"
  },
  {
    "movement_type": "Shrinkage",
    "movimientos": 1,
    "cantidad": "1.00"
  },
  {
    "movement_type": "Adjustment",
    "movimientos": 1,
    "cantidad": "3.00"
  }
]
```

**SQL generada**

```sql
SELECT im.movement_type AS tipo_movimiento, COUNT(*) AS cantidad_movimientos, COALESCE(SUM(im.quantity), 0) AS total_cantidad FROM public.inventory_movement AS im WHERE im.moved_at >= CAST('2026-08-01' AS DATE) AND im.moved_at < CAST('2026-09-01' AS DATE) GROUP BY im.movement_type LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "tipo_movimiento": "Purchase",
    "cantidad_movimientos": "1",
    "total_cantidad": "20.00"
  },
  {
    "tipo_movimiento": "Sale",
    "cantidad_movimientos": "1",
    "total_cantidad": "2.00"
  },
  {
    "tipo_movimiento": "Shrinkage",
    "cantidad_movimientos": "1",
    "total_cantidad": "1.00"
  },
  {
    "tipo_movimiento": "Adjustment",
    "cantidad_movimientos": "1",
    "total_cantidad": "3.00"
  }
]
```

</details>

<details><summary>TEST-268 — EX=True, VES=0.97</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=0.96629100000000001 -->

**Pregunta**

¿Qué productos tuvieron salidas por venta y cuántas unidades en agosto de 2026?

**SQL gold**

```sql
SELECT p.name, SUM(im.quantity) AS cantidad FROM inventory_movement im JOIN product p ON p.id = im.product_id WHERE im.movement_type = 'Sale' AND im.moved_at >= DATE '2026-08-01' AND im.moved_at < DATE '2026-09-01' GROUP BY p.id, p.name ORDER BY cantidad DESC LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "name": "Pollo a la brasa de prueba",
    "cantidad": "2.00"
  }
]
```

**SQL generada**

```sql
SELECT p.name AS producto, COALESCE(SUM(im.quantity), 0) AS unidades_vendidas FROM public.inventory_movement AS im JOIN public.product AS p ON im.product_id = p.id WHERE im.movement_type = 'Sale' AND im.moved_at >= CAST('2026-08-01' AS DATE) AND im.moved_at < CAST('2026-09-01' AS DATE) GROUP BY p.name ORDER BY unidades_vendidas DESC LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "producto": "Pollo a la brasa de prueba",
    "unidades_vendidas": "2.00"
  }
]
```

</details>

<details><summary>TEST-269 — EX=True, VES=0.98</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=0.98399599999999998 -->

**Pregunta**

¿Qué productos tuvieron mermas y qué cantidad en agosto de 2026?

**SQL gold**

```sql
SELECT p.name, SUM(im.quantity) AS cantidad FROM inventory_movement im JOIN product p ON p.id = im.product_id WHERE im.movement_type = 'Shrinkage' AND im.moved_at >= DATE '2026-08-01' AND im.moved_at < DATE '2026-09-01' GROUP BY p.id, p.name ORDER BY cantidad DESC LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "name": "Pollo entero de prueba",
    "cantidad": "1.00"
  }
]
```

**SQL generada**

```sql
SELECT p.name AS producto, COALESCE(SUM(im.quantity), 0) AS cantidad FROM public.inventory_movement AS im JOIN public.product AS p ON im.product_id = p.id WHERE im.movement_type = 'Shrinkage' AND im.moved_at >= CAST('2026-08-01' AS DATE) AND im.moved_at < CAST('2026-09-01' AS DATE) GROUP BY p.name ORDER BY cantidad DESC LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "producto": "Pollo entero de prueba",
    "cantidad": "1.00"
  }
]
```

</details>

<details><summary>TEST-270 — EX=True, VES=1.00</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=1 -->

**Pregunta**

¿Qué insumos ingresaron por compras y en qué cantidad durante agosto de 2026?

**SQL gold**

```sql
SELECT p.name, SUM(im.quantity) AS cantidad FROM inventory_movement im JOIN product p ON p.id = im.product_id WHERE im.movement_type = 'Purchase' AND im.moved_at >= DATE '2026-08-01' AND im.moved_at < DATE '2026-09-01' GROUP BY p.id, p.name ORDER BY cantidad DESC LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "name": "Pollo entero de prueba",
    "cantidad": "20.00"
  }
]
```

**SQL generada**

```sql
SELECT p.name AS producto, COALESCE(SUM(im.quantity), 0) AS cantidad FROM public.inventory_movement AS im JOIN public.product AS p ON im.product_id = p.id WHERE im.movement_type = 'Purchase' AND im.moved_at >= CAST('2026-08-01' AS DATE) AND im.moved_at < CAST('2026-09-01' AS DATE) GROUP BY p.name ORDER BY cantidad DESC LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "producto": "Pollo entero de prueba",
    "cantidad": "20.00"
  }
]
```

</details>

<details><summary>TEST-271 — EX=True, VES=0.99</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=0.99231499999999995 -->

**Pregunta**

¿Cuántas transformaciones no anuladas hubo en agosto de 2026?

**SQL gold**

```sql
SELECT COUNT(*) AS total FROM transformation t WHERE t.annulled = FALSE AND t.date >= DATE '2026-08-01' AND t.date < DATE '2026-09-01' LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "total": 1
  }
]
```

**SQL generada**

```sql
SELECT COUNT(*) AS total_transformaciones FROM public.transformation AS t WHERE t.annulled = FALSE AND t.date >= CAST('2026-08-01' AS DATE) AND t.date < CAST('2026-09-01' AS DATE) LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "total_transformaciones": "1"
  }
]
```

</details>

<details><summary>TEST-272 — EX=True, VES=1.00</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=1 -->

**Pregunta**

¿Qué cantidades de tipo Consumo y Producido hubo en transformaciones no anuladas durante agosto de 2026?

**SQL gold**

```sql
SELECT ti.item_type, SUM(ti.quantity) AS cantidad FROM transformation t JOIN transformation_item ti ON ti.transformation_id = t.id WHERE t.annulled = FALSE AND t.date >= DATE '2026-08-01' AND t.date < DATE '2026-09-01' GROUP BY ti.item_type ORDER BY ti.item_type LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "item_type": "Consumo",
    "cantidad": "5.00"
  },
  {
    "item_type": "Producido",
    "cantidad": "2.00"
  }
]
```

**SQL generada**

```sql
SELECT ti.item_type AS tipo, SUM(ti.quantity) AS total_cantidad FROM public.transformation_item AS ti JOIN public.transformation AS t ON ti.transformation_id = t.id WHERE t.annulled = FALSE AND t.date >= CAST('2026-08-01' AS DATE) AND t.date < CAST('2026-09-01' AS DATE) AND ti.item_type IN ('Consumo', 'Producido') GROUP BY ti.item_type LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "tipo": "Consumo",
    "total_cantidad": "5.00"
  },
  {
    "tipo": "Producido",
    "total_cantidad": "2.00"
  }
]
```

</details>

<details><summary>TEST-273 — EX=True, VES=1.00</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=1 -->

**Pregunta**

¿Qué productos tuvieron ajustes de inventario y en qué cantidad en agosto de 2026?

**SQL gold**

```sql
SELECT p.name, SUM(im.quantity) AS cantidad FROM inventory_movement im JOIN product p ON p.id = im.product_id WHERE im.movement_type = 'Adjustment' AND im.moved_at >= DATE '2026-08-01' AND im.moved_at < DATE '2026-09-01' GROUP BY p.id, p.name ORDER BY cantidad DESC LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "name": "Pollo entero de prueba",
    "cantidad": "3.00"
  }
]
```

**SQL generada**

```sql
SELECT p.name AS name, SUM(im.quantity) AS total_adjusted FROM public.inventory_movement AS im JOIN public.product AS p ON im.product_id = p.id WHERE im.movement_type = 'Adjustment' AND im.moved_at >= CAST('2026-08-01' AS DATE) AND im.moved_at < CAST('2026-09-01' AS DATE) GROUP BY p.name LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "name": "Pollo entero de prueba",
    "total_adjusted": "3.00"
  }
]
```

</details>

<details><summary>TEST-274 — EX=True, VES=0.50</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=0.49977300000000002 -->

**Pregunta**

¿Cuánto sumaron el debe y el haber de los asientos registrados en agosto de 2026?

**SQL gold**

```sql
SELECT COALESCE(SUM(jed.debit), 0) AS total_debe, COALESCE(SUM(jed.credit), 0) AS total_haber FROM journal_entry je JOIN journal_entry_detail jed ON jed.entry_id = je.id WHERE je.status = TRUE AND je.entry_date >= DATE '2026-08-01' AND je.entry_date < DATE '2026-09-01' LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "total_debe": "100.00",
    "total_haber": "100.00"
  }
]
```

**SQL generada**

```sql
SELECT COALESCE(SUM(jed.debit), 0) AS total_debe, COALESCE(SUM(jed.credit), 0) AS total_haber FROM public.journal_entry AS je JOIN public.journal_entry_detail AS jed ON jed.entry_id = je.id WHERE (je.entry_date >= CAST('2026-08-01' AS DATE) AND je.entry_date < CAST('2026-09-01' AS DATE)) AND je.status = TRUE LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "total_debe": "100.00",
    "total_haber": "100.00"
  }
]
```

</details>

<details><summary>TEST-275 — EX=True, VES=1.00</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=1 -->

**Pregunta**

¿Cuál fue el saldo neto por cuenta contable en agosto de 2026?

**SQL gold**

```sql
SELECT aa.code, aa.name, SUM(jed.debit) - SUM(jed.credit) AS saldo FROM journal_entry je JOIN journal_entry_detail jed ON jed.entry_id = je.id JOIN accounting_account aa ON aa.id = jed.account_id WHERE je.status = TRUE AND je.entry_date >= DATE '2026-08-01' AND je.entry_date < DATE '2026-09-01' GROUP BY aa.id, aa.code, aa.name ORDER BY aa.code LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "code": "104",
    "name": "Bancos - Cuentas Corrientes",
    "saldo": "-100.00"
  },
  {
    "code": "421",
    "name": "Cuentas por Pagar Comerciales - Terceros",
    "saldo": "100.00"
  }
]
```

**SQL generada**

```sql
SELECT aa.code AS code, aa.name AS name, COALESCE(SUM(jed.debit), 0) - COALESCE(SUM(jed.credit), 0) AS saldo FROM public.journal_entry AS je JOIN public.journal_entry_detail AS jed ON jed.entry_id = je.id JOIN public.accounting_account AS aa ON jed.account_id = aa.id WHERE (je.entry_date >= CAST('2026-08-01' AS DATE) AND je.entry_date < CAST('2026-09-01' AS DATE)) AND je.status = TRUE GROUP BY aa.code, aa.name LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "code": "104",
    "name": "Bancos - Cuentas Corrientes",
    "saldo": "-100.00"
  },
  {
    "code": "421",
    "name": "Cuentas por Pagar Comerciales - Terceros",
    "saldo": "100.00"
  }
]
```

</details>

<details><summary>TEST-276 — EX=True, VES=1.00</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=1 -->

**Pregunta**

¿Cuántos asientos registrados hubo por diario en agosto de 2026?

**SQL gold**

```sql
SELECT je.book, COUNT(*) AS total FROM journal_entry je WHERE je.status = TRUE AND je.entry_date >= DATE '2026-08-01' AND je.entry_date < DATE '2026-09-01' GROUP BY je.book ORDER BY total DESC LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "book": "Diario",
    "total": 1
  }
]
```

**SQL generada**

```sql
SELECT je.book AS diario, COUNT(DISTINCT je.id) AS total_asientos FROM public.journal_entry AS je WHERE (je.entry_date >= CAST('2026-08-01' AS DATE) AND je.entry_date < CAST('2026-09-01' AS DATE)) AND je.status = TRUE GROUP BY je.book LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "diario": "Diario",
    "total_asientos": "1"
  }
]
```

</details>

<details><summary>TEST-277 — EX=True, VES=1.00</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=1 -->

**Pregunta**

¿Qué asientos registrados no cuadraron entre debe y haber en agosto de 2026? Indica el código, la fecha, el total al debe y el total al haber de cada asiento.

**SQL gold**

```sql
SELECT je.code, je.entry_date, SUM(jed.debit) AS total_debe, SUM(jed.credit) AS total_haber FROM journal_entry je JOIN journal_entry_detail jed ON jed.entry_id = je.id WHERE je.status = TRUE AND je.entry_date >= DATE '2026-08-01' AND je.entry_date < DATE '2026-09-01' GROUP BY je.id, je.code, je.entry_date HAVING ABS(SUM(jed.debit) - SUM(jed.credit)) > 0.01 ORDER BY je.entry_date DESC LIMIT 50
```

**Respuesta SQL gold**

```json
[]
```

**SQL generada**

```sql
SELECT je.code AS code, je.entry_date AS entry_date, SUM(jed.debit) AS total_debe, SUM(jed.credit) AS total_haber FROM public.journal_entry AS je JOIN public.journal_entry_detail AS jed ON jed.entry_id = je.id WHERE (je.entry_date >= CAST('2026-08-01' AS DATE) AND je.entry_date < CAST('2026-09-01' AS DATE)) AND je.status = TRUE GROUP BY je.id, je.code, je.entry_date HAVING ABS(SUM(jed.debit) - SUM(jed.credit)) > 0.01 LIMIT 50
```

**Respuesta SQL generada**

```json
[]
```

</details>

<details><summary>TEST-278 — EX=True, VES=0.95</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=0.94982299999999997 -->

**Pregunta**

¿Cuál fue el saldo neto del elemento contable 1 en agosto de 2026?

**SQL gold**

```sql
SELECT COALESCE(SUM(jed.debit), 0) - COALESCE(SUM(jed.credit), 0) AS saldo FROM journal_entry je JOIN journal_entry_detail jed ON jed.entry_id = je.id JOIN accounting_account aa ON aa.id = jed.account_id WHERE je.status = TRUE AND aa.code LIKE '1%' AND je.entry_date >= DATE '2026-08-01' AND je.entry_date < DATE '2026-09-01' LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "saldo": "-100.00"
  }
]
```

**SQL generada**

```sql
SELECT COALESCE(SUM(jed.debit), 0) - COALESCE(SUM(jed.credit), 0) AS saldo_neto FROM public.journal_entry_detail AS jed JOIN public.journal_entry AS je ON jed.entry_id = je.id JOIN public.accounting_account AS aa ON jed.account_id = aa.id WHERE (aa.code LIKE '1%' AND je.entry_date >= CAST('2026-08-01' AS DATE) AND je.entry_date < CAST('2026-09-01' AS DATE)) AND je.status = TRUE LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "saldo_neto": "-100.00"
  }
]
```

</details>

<details><summary>TEST-279 — EX=True, VES=0.98</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=0.97692299999999999 -->

**Pregunta**

¿Cuánto sumaron el debe y el haber por tipo de cuenta en agosto de 2026?

**SQL gold**

```sql
SELECT aa.type, SUM(jed.debit) AS total_debe, SUM(jed.credit) AS total_haber FROM journal_entry je JOIN journal_entry_detail jed ON jed.entry_id = je.id JOIN accounting_account aa ON aa.id = jed.account_id WHERE je.status = TRUE AND je.entry_date >= DATE '2026-08-01' AND je.entry_date < DATE '2026-09-01' GROUP BY aa.type ORDER BY aa.type LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "type": "Activo",
    "total_debe": "0.00",
    "total_haber": "100.00"
  },
  {
    "type": "Pasivo",
    "total_debe": "100.00",
    "total_haber": "0.00"
  }
]
```

**SQL generada**

```sql
SELECT aa.type AS tipo, COALESCE(SUM(jed.debit), 0) AS total_debe, COALESCE(SUM(jed.credit), 0) AS total_haber FROM public.journal_entry_detail AS jed JOIN public.journal_entry AS je ON jed.entry_id = je.id JOIN public.accounting_account AS aa ON jed.account_id = aa.id WHERE (je.entry_date >= CAST('2026-08-01' AS DATE) AND je.entry_date < CAST('2026-09-01' AS DATE)) AND je.status = TRUE GROUP BY aa.type LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "tipo": "Activo",
    "total_debe": "0.00",
    "total_haber": "100.00"
  },
  {
    "tipo": "Pasivo",
    "total_debe": "100.00",
    "total_haber": "0.00"
  }
]
```

</details>

<details><summary>TEST-280 — EX=True, VES=0.98</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=0.97933400000000004 -->

**Pregunta**

¿Cuántos periodos contables con estado abierto estuvieron vigentes en algún momento de agosto de 2026?

**SQL gold**

```sql
SELECT COUNT(*) AS total FROM accounting_period ap WHERE ap.status = 'OPEN' AND ap.start_date < DATE '2026-09-01' AND ap.end_date >= DATE '2026-08-01' LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "total": 1
  }
]
```

**SQL generada**

```sql
SELECT COUNT(*) AS periodos_abiertos FROM public.accounting_period AS ap WHERE ap.status = 'OPEN' AND ap.start_date < CAST('2026-09-01' AS DATE) AND ap.end_date >= CAST('2026-08-01' AS DATE) LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "periodos_abiertos": "1"
  }
]
```

</details>

<details><summary>TEST-281 — EX=True, VES=0.82</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=0.82186499999999996 -->

**Pregunta**

¿Cuál fue el importe total de los comprobantes emitidos en septiembre de 2026?

**SQL gold**

```sql
SELECT COALESCE(SUM(si.total_amount), 0) AS total FROM sales_invoice si WHERE si.status = 'Issued' AND si.issued_at >= DATE '2026-09-01' AND si.issued_at < DATE '2026-10-01' LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "total": "165.00"
  }
]
```

**SQL generada**

```sql
SELECT COALESCE(SUM(si.total_amount), 0) AS total_importe FROM public.sales_invoice AS si WHERE si.issued_at >= CAST('2026-09-01' AS DATE) AND si.issued_at < CAST('2026-10-01' AS DATE) LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "total_importe": "165.00"
  }
]
```

</details>

<details><summary>TEST-282 — EX=True, VES=0.98</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=0.98040400000000005 -->

**Pregunta**

¿Cuánto se facturó por cada tipo de comprobante en septiembre de 2026?

**SQL gold**

```sql
SELECT si.voucher_type, SUM(si.total_amount) AS total FROM sales_invoice si WHERE si.status = 'Issued' AND si.issued_at >= DATE '2026-09-01' AND si.issued_at < DATE '2026-10-01' GROUP BY si.voucher_type ORDER BY total DESC LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "voucher_type": "Boleta",
    "total": "110.00"
  },
  {
    "voucher_type": "Factura",
    "total": "55.00"
  }
]
```

**SQL generada**

```sql
SELECT si.voucher_type AS tipo_comprobante, SUM(si.total_amount) AS total_facturado FROM public.sales_invoice AS si WHERE si.issued_at >= CAST('2026-09-01' AS DATE) AND si.issued_at < CAST('2026-10-01' AS DATE) GROUP BY si.voucher_type LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "tipo_comprobante": "Boleta",
    "total_facturado": "110.00"
  },
  {
    "tipo_comprobante": "Factura",
    "total_facturado": "55.00"
  }
]
```

</details>

<details><summary>TEST-283 — EX=True, VES=1.00</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=1 -->

**Pregunta**

¿Cuánto se cobró por cada medio de pago en septiembre de 2026?

**SQL gold**

```sql
SELECT pt.name AS medio, SUM(sp.amount) AS total FROM sales_payment sp JOIN payment_type pt ON pt.id = sp.payment_type_id WHERE sp.paid_at >= DATE '2026-09-01' AND sp.paid_at < DATE '2026-10-01' GROUP BY pt.id, pt.name ORDER BY total DESC LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "medio": "Tarjeta",
    "total": "95.00"
  },
  {
    "medio": "Efectivo",
    "total": "70.00"
  }
]
```

**SQL generada**

```sql
SELECT pt.name AS medio_pago, COALESCE(SUM(sp.amount), 0) AS total_cobrado FROM public.sales_payment AS sp JOIN public.payment_type AS pt ON sp.payment_type_id = pt.id WHERE sp.paid_at >= CAST('2026-09-01' AS DATE) AND sp.paid_at < CAST('2026-10-01' AS DATE) GROUP BY pt.name ORDER BY total_cobrado DESC LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "medio_pago": "Tarjeta",
    "total_cobrado": "95.00"
  },
  {
    "medio_pago": "Efectivo",
    "total_cobrado": "70.00"
  }
]
```

</details>

<details><summary>TEST-284 — EX=True, VES=1.00</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=1 -->

**Pregunta**

¿Cuántos pedidos cerrados para llevar hubo en septiembre de 2026?

**SQL gold**

```sql
SELECT COUNT(*) AS total FROM sales_order so WHERE so.order_type = 'Llevar' AND so.status = 'Closed' AND so.ordered_at >= DATE '2026-09-01' AND so.ordered_at < DATE '2026-10-01' LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "total": 1
  }
]
```

**SQL generada**

```sql
SELECT COUNT(*) AS total_pedidos FROM public.sales_order AS so WHERE so.order_type = 'Llevar' AND so.status = 'Closed' AND so.ordered_at >= CAST('2026-09-01' AS DATE) AND so.ordered_at < CAST('2026-10-01' AS DATE) LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "total_pedidos": "1"
  }
]
```

</details>

<details><summary>TEST-285 — EX=True, VES=1.00</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=1 -->

**Pregunta**

¿Qué productos vendieron más unidades en pedidos cerrados durante septiembre de 2026?

**SQL gold**

```sql
SELECT p.name, SUM(oi.quantity) AS unidades FROM sales_order so JOIN order_item oi ON oi.order_id = so.id JOIN product p ON p.id = oi.product_id WHERE so.status = 'Closed' AND p.sellable = TRUE AND so.ordered_at >= DATE '2026-09-01' AND so.ordered_at < DATE '2026-10-01' GROUP BY p.id, p.name ORDER BY unidades DESC LIMIT 5
```

**Respuesta SQL gold**

```json
[
  {
    "name": "Pollo a la brasa de prueba",
    "unidades": 3
  }
]
```

**SQL generada**

```sql
SELECT p.name AS producto, SUM(oi.quantity) AS unidades_vendidas FROM public.sales_order AS so JOIN public.order_item AS oi ON oi.order_id = so.id JOIN public.product AS p ON p.id = oi.product_id WHERE so.status = 'Closed' AND so.ordered_at >= CAST('2026-09-01' AS DATE) AND so.ordered_at < CAST('2026-10-01' AS DATE) GROUP BY p.name ORDER BY unidades_vendidas DESC LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "producto": "Pollo a la brasa de prueba",
    "unidades_vendidas": "3"
  }
]
```

</details>

<details><summary>TEST-286 — EX=True, VES=0.99</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=0.98590999999999995 -->

**Pregunta**

¿Cuál fue el total vendido por canal de pedido en septiembre de 2026?

**SQL gold**

```sql
SELECT so.order_type, SUM(oi.subtotal) AS total FROM sales_order so JOIN order_item oi ON oi.order_id = so.id WHERE so.status = 'Closed' AND so.ordered_at >= DATE '2026-09-01' AND so.ordered_at < DATE '2026-10-01' GROUP BY so.order_type ORDER BY total DESC LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "order_type": "Mesa",
    "total": "110.00"
  },
  {
    "order_type": "Llevar",
    "total": "55.00"
  }
]
```

**SQL generada**

```sql
SELECT so.order_type AS canal, COALESCE(SUM(si.total_amount), 0) AS total_vendido FROM public.sales_invoice AS si JOIN public.sales_order AS so ON si.order_id = so.id WHERE si.issued_at >= CAST('2026-09-01' AS DATE) AND si.issued_at < CAST('2026-10-01' AS DATE) GROUP BY so.order_type LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "canal": "Llevar",
    "total_vendido": "55.00"
  },
  {
    "canal": "Mesa",
    "total_vendido": "110.00"
  }
]
```

</details>

<details><summary>TEST-287 — EX=True, VES=0.99</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=0.98788299999999996 -->

**Pregunta**

¿Cuántos pedidos cerrados se atendieron en cada mesa durante septiembre de 2026?

**SQL gold**

```sql
SELECT dt.number AS mesa, COUNT(DISTINCT so.id) AS pedidos FROM sales_order so JOIN order_table ot ON ot.order_id = so.id JOIN dining_table dt ON dt.id = ot.table_id WHERE so.status = 'Closed' AND so.order_type = 'Mesa' AND so.ordered_at >= DATE '2026-09-01' AND so.ordered_at < DATE '2026-10-01' GROUP BY dt.id, dt.number ORDER BY dt.number LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "mesa": 99,
    "pedidos": 1
  }
]
```

**SQL generada**

```sql
SELECT dt.number AS mesa, COUNT(*) AS pedidos_cerrados FROM public.sales_order AS so JOIN public.order_table AS ot ON ot.order_id = so.id JOIN public.dining_table AS dt ON dt.id = ot.table_id WHERE so.status = 'Closed' AND so.ordered_at >= CAST('2026-09-01' AS DATE) AND so.ordered_at < CAST('2026-10-01' AS DATE) GROUP BY dt.number ORDER BY mesa LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "mesa": "99",
    "pedidos_cerrados": "1"
  }
]
```

</details>

<details><summary>TEST-288 — EX=False, VES=0.00</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=false ves=0 -->

**Pregunta**

¿Cuál fue el total de facturas de compra activas en septiembre de 2026?

**SQL gold**

```sql
SELECT COALESCE(SUM(pi.total_amount), 0) AS total FROM purchase_invoice pi WHERE pi.active = TRUE AND pi.issued_at >= DATE '2026-09-01' AND pi.issued_at < DATE '2026-10-01' LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "total": "236.00"
  }
]
```

**SQL generada**

```sql
SELECT COUNT(*) AS total_facturas FROM public.purchase_invoice AS pi WHERE pi.active = TRUE AND pi.issued_at >= CAST('2026-09-01' AS DATE) AND pi.issued_at < CAST('2026-10-01' AS DATE) LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "total_facturas": "1"
  }
]
```

</details>

<details><summary>TEST-289 — EX=True, VES=1.00</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=1 -->

**Pregunta**

¿Cuánto se compró a cada proveedor en septiembre de 2026?

**SQL gold**

```sql
SELECT s.business_name AS proveedor, SUM(pi.total_amount) AS total FROM purchase_invoice pi JOIN supplier s ON s.id = pi.supplier_id WHERE pi.active = TRUE AND pi.issued_at >= DATE '2026-09-01' AND pi.issued_at < DATE '2026-10-01' GROUP BY s.id, s.business_name ORDER BY total DESC LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "proveedor": "Avícola Buen Sabor de Prueba",
    "total": "236.00"
  }
]
```

**SQL generada**

```sql
SELECT s.business_name AS business_name, COALESCE(SUM(pi.total_amount), 0) AS total_comprado FROM public.purchase_invoice AS pi JOIN public.supplier AS s ON pi.supplier_id = s.id WHERE pi.issued_at >= CAST('2026-09-01' AS DATE) AND pi.issued_at < CAST('2026-10-01' AS DATE) GROUP BY s.business_name LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "business_name": "Avícola Buen Sabor de Prueba",
    "total_comprado": "236.00"
  }
]
```

</details>

<details><summary>TEST-290 — EX=True, VES=0.99</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=0.98748899999999995 -->

**Pregunta**

¿Cuánto se pagó por cada medio de pago a proveedores en septiembre de 2026?

**SQL gold**

```sql
SELECT pt.name AS medio, SUM(pp.amount) AS total FROM purchase_payment pp JOIN payment_type pt ON pt.id = pp.payment_type_id WHERE pp.paid_at >= DATE '2026-09-01' AND pp.paid_at < DATE '2026-10-01' GROUP BY pt.id, pt.name ORDER BY total DESC LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "medio": "Efectivo",
    "total": "100.00"
  }
]
```

**SQL generada**

```sql
SELECT pt.name AS medio_pago, COALESCE(SUM(pp.amount), 0) AS total_pagado FROM public.purchase_payment AS pp JOIN public.purchase_invoice AS pi ON pp.purchase_invoice_id = pi.id JOIN public.payment_type AS pt ON pp.payment_type_id = pt.id WHERE pp.paid_at >= CAST('2026-09-01' AS DATE) AND pp.paid_at < CAST('2026-10-01' AS DATE) GROUP BY pt.name LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "medio_pago": "Efectivo",
    "total_pagado": "100.00"
  }
]
```

</details>

<details><summary>TEST-291 — EX=True, VES=1.00</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=1 -->

**Pregunta**

¿Cuánto se gastó por categoría en compras informales durante septiembre de 2026?

**SQL gold**

```sql
SELECT ip.expense_category, SUM(ip.amount_paid) AS total FROM informal_purchase ip WHERE ip.annulled = FALSE AND ip.date >= DATE '2026-09-01' AND ip.date < DATE '2026-10-01' GROUP BY ip.expense_category ORDER BY total DESC LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "expense_category": "CleaningSupplies",
    "total": "38.00"
  }
]
```

**SQL generada**

```sql
SELECT ip.expense_category AS categoria, COALESCE(SUM(ip.amount_paid), 0) AS total_gastado FROM public.informal_purchase AS ip WHERE ip.date >= CAST('2026-09-01' AS DATE) AND ip.date < CAST('2026-10-01' AS DATE) GROUP BY ip.expense_category LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "categoria": "CleaningSupplies",
    "total_gastado": "38.00"
  }
]
```

</details>

<details><summary>TEST-292 — EX=True, VES=0.99</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=0.98944799999999999 -->

**Pregunta**

¿Cuántas órdenes de compra hubo por estado en septiembre de 2026?

**SQL gold**

```sql
SELECT po.status, COUNT(*) AS total FROM purchase_order po WHERE po.issued_at >= DATE '2026-09-01' AND po.issued_at < DATE '2026-10-01' GROUP BY po.status ORDER BY total DESC LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "status": "Pending",
    "total": 1
  },
  {
    "status": "FullyReceived",
    "total": 1
  }
]
```

**SQL generada**

```sql
SELECT po.status AS estado, COUNT(*) AS total_ordenes FROM public.purchase_order AS po WHERE po.issued_at >= CAST('2026-09-01' AS DATE) AND po.issued_at < CAST('2026-10-01' AS DATE) GROUP BY po.status LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "estado": "Pending",
    "total_ordenes": "1"
  },
  {
    "estado": "FullyReceived",
    "total_ordenes": "1"
  }
]
```

</details>

<details><summary>TEST-293 — EX=True, VES=0.97</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=0.97118499999999996 -->

**Pregunta**

¿Cuántas unidades recibidas hubo por producto en órdenes de compra de septiembre de 2026?

**SQL gold**

```sql
SELECT p.name, SUM(poi.quantity_received) AS unidades FROM purchase_order po JOIN purchase_order_item poi ON poi.purchase_order_id = po.id JOIN product p ON p.id = poi.product_id WHERE po.issued_at >= DATE '2026-09-01' AND po.issued_at < DATE '2026-10-01' GROUP BY p.id, p.name ORDER BY unidades DESC LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "name": "Pollo entero de prueba",
    "unidades": "20.00"
  }
]
```

**SQL generada**

```sql
SELECT p.name AS producto, COALESCE(SUM(poi.quantity_received), 0) AS unidades_recibidas FROM public.purchase_order AS po JOIN public.purchase_order_item AS poi ON poi.purchase_order_id = po.id JOIN public.product AS p ON p.id = poi.product_id WHERE po.issued_at >= CAST('2026-09-01' AS DATE) AND po.issued_at < CAST('2026-10-01' AS DATE) GROUP BY p.name LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "producto": "Pollo entero de prueba",
    "unidades_recibidas": "20.00"
  }
]
```

</details>

<details><summary>TEST-294 — EX=False, VES=0.00</summary>

<!-- sql-agent-case exact=false succeeded=false accuracy=false ves=0 -->

**Pregunta**

¿Qué facturas de compra activas tienen saldo pendiente en septiembre de 2026? Indica el proveedor, la serie, el número y el saldo pendiente de cada factura.

**SQL gold**

```sql
SELECT s.business_name AS proveedor, pi.series, pi.number, pi.total_amount - COALESCE(SUM(pp.amount), 0) AS saldo_pendiente FROM purchase_invoice pi JOIN supplier s ON s.id = pi.supplier_id LEFT JOIN purchase_payment pp ON pp.purchase_invoice_id = pi.id WHERE pi.active = TRUE AND pi.issued_at >= DATE '2026-09-01' AND pi.issued_at < DATE '2026-10-01' GROUP BY s.id, s.business_name, pi.id, pi.series, pi.number, pi.total_amount HAVING pi.total_amount - COALESCE(SUM(pp.amount), 0) > 0 ORDER BY saldo_pendiente DESC LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "proveedor": "Avícola Buen Sabor de Prueba",
    "series": "F026",
    "number": 990009,
    "saldo_pendiente": "136.00"
  }
]
```

**SQL generada**

```sql
[SIN SQL]
```

**Respuesta SQL generada**

```json
[NO EJECUTADA]
```

</details>

<details><summary>TEST-295 — EX=True, VES=1.00</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=1 -->

**Pregunta**

¿Cuál fue el total de egresos de caja en septiembre de 2026?

**SQL gold**

```sql
SELECT COALESCE(SUM(cm.amount), 0) AS total FROM cash_movement cm WHERE cm.type = 'EXPENSE' AND cm.created_at >= DATE '2026-09-01' AND cm.created_at < DATE '2026-10-01' LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "total": "45.00"
  }
]
```

**SQL generada**

```sql
SELECT COALESCE(SUM(cm.amount), 0) AS total_expenses FROM public.cash_movement AS cm JOIN public.cash_session AS cs ON cm.session_id = cs.id WHERE cm.type = 'EXPENSE' AND cm.created_at >= CAST('2026-09-01' AS DATE) AND cm.created_at < CAST('2026-10-01' AS DATE) LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "total_expenses": "45.00"
  }
]
```

</details>

<details><summary>TEST-296 — EX=False, VES=0.00</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=false ves=0 -->

**Pregunta**

¿Cuál fue el total de ingresos registrados en caja en septiembre de 2026?

**SQL gold**

```sql
SELECT COALESCE(SUM(cm.amount), 0) AS total FROM cash_movement cm WHERE cm.type = 'INCOME' AND cm.created_at >= DATE '2026-09-01' AND cm.created_at < DATE '2026-10-01' LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "total": "120.00"
  }
]
```

**SQL generada**

```sql
SELECT COALESCE(SUM(cs.sales_cash), 0) AS total_ingresos_caja FROM public.cash_session AS cs WHERE cs.closed_at >= CAST('2026-09-01' AS DATE) AND cs.closed_at < CAST('2026-10-01' AS DATE) LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "total_ingresos_caja": "850.00"
  }
]
```

</details>

<details><summary>TEST-297 — EX=True, VES=1.00</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=1 -->

**Pregunta**

¿Cuántas sesiones cerradas tuvo cada caja durante septiembre de 2026?

**SQL gold**

```sql
SELECT cr.name AS caja, COUNT(*) AS sesiones FROM cash_session cs JOIN cash_register cr ON cr.id = cs.cash_register_id WHERE cs.status = 'CLOSED' AND cs.closed_at >= DATE '2026-09-01' AND cs.closed_at < DATE '2026-10-01' GROUP BY cr.id, cr.name ORDER BY sesiones DESC LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "caja": "Caja de Prueba",
    "sesiones": 1
  }
]
```

**SQL generada**

```sql
SELECT cr.name AS caja, COUNT(cs.id) AS sesiones_cerradas FROM public.cash_session AS cs JOIN public.cash_register AS cr ON cs.cash_register_id = cr.id WHERE cs.status = 'CLOSED' AND cs.closed_at >= CAST('2026-09-01' AS DATE) AND cs.closed_at < CAST('2026-10-01' AS DATE) GROUP BY cr.name ORDER BY caja LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "caja": "Caja de Prueba",
    "sesiones_cerradas": "1"
  }
]
```

</details>

<details><summary>TEST-298 — EX=True, VES=1.00</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=1 -->

**Pregunta**

¿Cuánto se registró en ventas en efectivo y otros medios, desglosado por caja, en las sesiones cerradas durante septiembre de 2026?

**SQL gold**

```sql
SELECT cr.name AS caja, SUM(cs.sales_cash) AS ventas_efectivo, SUM(cs.sales_other) AS ventas_otros FROM cash_session cs JOIN cash_register cr ON cr.id = cs.cash_register_id WHERE cs.status = 'CLOSED' AND cs.closed_at >= DATE '2026-09-01' AND cs.closed_at < DATE '2026-10-01' GROUP BY cr.id, cr.name ORDER BY caja LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "caja": "Caja de Prueba",
    "ventas_efectivo": "850.00",
    "ventas_otros": "420.00"
  }
]
```

**SQL generada**

```sql
SELECT cr.name AS caja, COALESCE(SUM(cs.sales_cash), 0) AS total_efectivo, COALESCE(SUM(cs.sales_other), 0) AS total_otros FROM public.cash_session AS cs JOIN public.cash_register AS cr ON cs.cash_register_id = cr.id WHERE cs.status = 'CLOSED' AND cs.closed_at >= CAST('2026-09-01' AS DATE) AND cs.closed_at < CAST('2026-10-01' AS DATE) GROUP BY cr.name LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "caja": "Caja de Prueba",
    "total_efectivo": "850.00",
    "total_otros": "420.00"
  }
]
```

</details>

<details><summary>TEST-299 — EX=True, VES=0.99</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=0.99149200000000004 -->

**Pregunta**

¿Cuál fue la suma de las diferencias de cierre de las sesiones cerradas en septiembre de 2026?

**SQL gold**

```sql
SELECT COALESCE(SUM(cs.difference), 0) AS diferencia FROM cash_session cs WHERE cs.status = 'CLOSED' AND cs.closed_at >= DATE '2026-09-01' AND cs.closed_at < DATE '2026-10-01' LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "diferencia": "-5.00"
  }
]
```

**SQL generada**

```sql
SELECT COALESCE(SUM(cs.difference), 0) AS suma_diferencias FROM public.cash_session AS cs WHERE cs.status = 'CLOSED' AND cs.closed_at >= CAST('2026-09-01' AS DATE) AND cs.closed_at < CAST('2026-10-01' AS DATE) LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "suma_diferencias": "-5.00"
  }
]
```

</details>

<details><summary>TEST-300 — EX=True, VES=1.00</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=0.99900999999999995 -->

**Pregunta**

¿Cuánto dinero se movió por tipo de movimiento de caja en septiembre de 2026?

**SQL gold**

```sql
SELECT cm.type, SUM(cm.amount) AS total FROM cash_movement cm WHERE cm.created_at >= DATE '2026-09-01' AND cm.created_at < DATE '2026-10-01' GROUP BY cm.type ORDER BY total DESC LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "type": "INCOME",
    "total": "120.00"
  },
  {
    "type": "EXPENSE",
    "total": "45.00"
  }
]
```

**SQL generada**

```sql
SELECT cm.type AS tipo_movimiento, COALESCE(SUM(cm.amount), 0) AS total_movido FROM public.cash_movement AS cm WHERE cm.created_at >= CAST('2026-09-01 00:00:00' AS TIMESTAMP) AND cm.created_at < CAST('2026-10-01 00:00:00' AS TIMESTAMP) GROUP BY cm.type LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "tipo_movimiento": "INCOME",
    "total_movido": "120.00"
  },
  {
    "tipo_movimiento": "EXPENSE",
    "total_movido": "45.00"
  }
]
```

</details>

<details><summary>TEST-301 — EX=True, VES=1.00</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=1 -->

**Pregunta**

¿Cuál fue el importe de los egresos manuales de caja, desglosado por caja registradora, en septiembre de 2026?

**SQL gold**

```sql
SELECT cr.name AS caja, SUM(cm.amount) AS egresos FROM cash_movement cm JOIN cash_session cs ON cs.id = cm.session_id JOIN cash_register cr ON cr.id = cs.cash_register_id WHERE cm.type = 'EXPENSE' AND cm.created_at >= DATE '2026-09-01' AND cm.created_at < DATE '2026-10-01' GROUP BY cr.id, cr.name ORDER BY egresos DESC LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "caja": "Caja de Prueba",
    "egresos": "45.00"
  }
]
```

**SQL generada**

```sql
SELECT cr.name AS caja_registradora, COALESCE(SUM(cm.amount), 0) AS total_egresos FROM public.cash_movement AS cm JOIN public.cash_session AS cs ON cm.session_id = cs.id JOIN public.cash_register AS cr ON cs.cash_register_id = cr.id WHERE cm.type = 'EXPENSE' AND cm.created_at >= CAST('2026-09-01' AS DATE) AND cm.created_at < CAST('2026-10-01' AS DATE) GROUP BY cr.name LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "caja_registradora": "Caja de Prueba",
    "total_egresos": "45.00"
  }
]
```

</details>

<details><summary>TEST-302 — EX=True, VES=0.99</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=0.99392100000000005 -->

**Pregunta**

¿Cuántos movimientos y qué cantidad hubo por tipo de movimiento de inventario en septiembre de 2026?

**SQL gold**

```sql
SELECT im.movement_type, COUNT(*) AS movimientos, SUM(im.quantity) AS cantidad FROM inventory_movement im WHERE im.moved_at >= DATE '2026-09-01' AND im.moved_at < DATE '2026-10-01' GROUP BY im.movement_type ORDER BY movimientos DESC LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "movement_type": "Purchase",
    "movimientos": 1,
    "cantidad": "20.00"
  },
  {
    "movement_type": "Sale",
    "movimientos": 1,
    "cantidad": "2.00"
  },
  {
    "movement_type": "Shrinkage",
    "movimientos": 1,
    "cantidad": "1.00"
  },
  {
    "movement_type": "Adjustment",
    "movimientos": 1,
    "cantidad": "3.00"
  }
]
```

**SQL generada**

```sql
SELECT im.movement_type AS tipo_movimiento, COUNT(*) AS total_movimientos, COALESCE(SUM(im.quantity), 0) AS cantidad_total FROM public.inventory_movement AS im WHERE im.moved_at >= CAST('2026-09-01' AS DATE) AND im.moved_at < CAST('2026-10-01' AS DATE) GROUP BY im.movement_type LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "tipo_movimiento": "Purchase",
    "total_movimientos": "1",
    "cantidad_total": "20.00"
  },
  {
    "tipo_movimiento": "Sale",
    "total_movimientos": "1",
    "cantidad_total": "2.00"
  },
  {
    "tipo_movimiento": "Shrinkage",
    "total_movimientos": "1",
    "cantidad_total": "1.00"
  },
  {
    "tipo_movimiento": "Adjustment",
    "total_movimientos": "1",
    "cantidad_total": "3.00"
  }
]
```

</details>

<details><summary>TEST-303 — EX=True, VES=1.00</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=1 -->

**Pregunta**

¿Qué productos tuvieron salidas por venta y cuántas unidades en septiembre de 2026?

**SQL gold**

```sql
SELECT p.name, SUM(im.quantity) AS cantidad FROM inventory_movement im JOIN product p ON p.id = im.product_id WHERE im.movement_type = 'Sale' AND im.moved_at >= DATE '2026-09-01' AND im.moved_at < DATE '2026-10-01' GROUP BY p.id, p.name ORDER BY cantidad DESC LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "name": "Pollo a la brasa de prueba",
    "cantidad": "2.00"
  }
]
```

**SQL generada**

```sql
SELECT p.name AS producto, SUM(im.quantity) AS unidades_vendidas FROM public.inventory_movement AS im JOIN public.product AS p ON im.product_id = p.id WHERE im.movement_type = 'Sale' AND im.moved_at >= CAST('2026-09-01' AS DATE) AND im.moved_at < CAST('2026-10-01' AS DATE) GROUP BY p.name ORDER BY unidades_vendidas DESC LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "producto": "Pollo a la brasa de prueba",
    "unidades_vendidas": "2.00"
  }
]
```

</details>

<details><summary>TEST-304 — EX=True, VES=0.98</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=0.98280400000000001 -->

**Pregunta**

¿Qué productos tuvieron mermas y qué cantidad en septiembre de 2026?

**SQL gold**

```sql
SELECT p.name, SUM(im.quantity) AS cantidad FROM inventory_movement im JOIN product p ON p.id = im.product_id WHERE im.movement_type = 'Shrinkage' AND im.moved_at >= DATE '2026-09-01' AND im.moved_at < DATE '2026-10-01' GROUP BY p.id, p.name ORDER BY cantidad DESC LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "name": "Pollo entero de prueba",
    "cantidad": "1.00"
  }
]
```

**SQL generada**

```sql
SELECT p.name AS producto, COALESCE(SUM(im.quantity), 0) AS cantidad_merma FROM public.inventory_movement AS im JOIN public.product AS p ON im.product_id = p.id WHERE im.movement_type = 'Shrinkage' AND im.moved_at >= CAST('2026-09-01' AS DATE) AND im.moved_at < CAST('2026-10-01' AS DATE) GROUP BY p.name ORDER BY cantidad_merma DESC LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "producto": "Pollo entero de prueba",
    "cantidad_merma": "1.00"
  }
]
```

</details>

<details><summary>TEST-305 — EX=True, VES=1.00</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=1 -->

**Pregunta**

¿Qué insumos ingresaron por compras y en qué cantidad durante septiembre de 2026?

**SQL gold**

```sql
SELECT p.name, SUM(im.quantity) AS cantidad FROM inventory_movement im JOIN product p ON p.id = im.product_id WHERE im.movement_type = 'Purchase' AND im.moved_at >= DATE '2026-09-01' AND im.moved_at < DATE '2026-10-01' GROUP BY p.id, p.name ORDER BY cantidad DESC LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "name": "Pollo entero de prueba",
    "cantidad": "20.00"
  }
]
```

**SQL generada**

```sql
SELECT p.name AS insumo, SUM(im.quantity) AS cantidad FROM public.inventory_movement AS im JOIN public.product AS p ON im.product_id = p.id WHERE im.movement_type = 'Purchase' AND im.moved_at >= CAST('2026-09-01 00:00:00' AS TIMESTAMP) AND im.moved_at < CAST('2026-10-01 00:00:00' AS TIMESTAMP) GROUP BY p.name LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "insumo": "Pollo entero de prueba",
    "cantidad": "20.00"
  }
]
```

</details>

<details><summary>TEST-306 — EX=True, VES=0.99</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=0.99064600000000003 -->

**Pregunta**

¿Cuántas transformaciones no anuladas hubo en septiembre de 2026?

**SQL gold**

```sql
SELECT COUNT(*) AS total FROM transformation t WHERE t.annulled = FALSE AND t.date >= DATE '2026-09-01' AND t.date < DATE '2026-10-01' LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "total": 1
  }
]
```

**SQL generada**

```sql
SELECT COUNT(*) AS total_transformaciones FROM public.transformation AS t WHERE t.annulled = FALSE AND t.date >= CAST('2026-09-01' AS DATE) AND t.date < CAST('2026-10-01' AS DATE) LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "total_transformaciones": "1"
  }
]
```

</details>

<details><summary>TEST-307 — EX=True, VES=1.00</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=1 -->

**Pregunta**

¿Qué cantidades de tipo Consumo y Producido hubo en transformaciones no anuladas durante septiembre de 2026?

**SQL gold**

```sql
SELECT ti.item_type, SUM(ti.quantity) AS cantidad FROM transformation t JOIN transformation_item ti ON ti.transformation_id = t.id WHERE t.annulled = FALSE AND t.date >= DATE '2026-09-01' AND t.date < DATE '2026-10-01' GROUP BY ti.item_type ORDER BY ti.item_type LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "item_type": "Consumo",
    "cantidad": "5.00"
  },
  {
    "item_type": "Producido",
    "cantidad": "2.00"
  }
]
```

**SQL generada**

```sql
SELECT ti.item_type AS tipo, SUM(ti.quantity) AS total_cantidad FROM public.transformation_item AS ti JOIN public.transformation AS t ON ti.transformation_id = t.id WHERE t.annulled = FALSE AND t.date >= CAST('2026-09-01' AS DATE) AND t.date < CAST('2026-10-01' AS DATE) AND ti.item_type IN ('Consumo', 'Producido') GROUP BY ti.item_type LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "tipo": "Consumo",
    "total_cantidad": "5.00"
  },
  {
    "tipo": "Producido",
    "total_cantidad": "2.00"
  }
]
```

</details>

<details><summary>TEST-308 — EX=True, VES=1.00</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=0.99645099999999998 -->

**Pregunta**

¿Qué productos tuvieron ajustes de inventario y en qué cantidad en septiembre de 2026?

**SQL gold**

```sql
SELECT p.name, SUM(im.quantity) AS cantidad FROM inventory_movement im JOIN product p ON p.id = im.product_id WHERE im.movement_type = 'Adjustment' AND im.moved_at >= DATE '2026-09-01' AND im.moved_at < DATE '2026-10-01' GROUP BY p.id, p.name ORDER BY cantidad DESC LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "name": "Pollo entero de prueba",
    "cantidad": "3.00"
  }
]
```

**SQL generada**

```sql
SELECT p.name AS producto, COALESCE(SUM(im.quantity), 0) AS cantidad_ajustada FROM public.inventory_movement AS im JOIN public.product AS p ON im.product_id = p.id WHERE im.movement_type = 'Adjustment' AND im.moved_at >= CAST('2026-09-01' AS DATE) AND im.moved_at < CAST('2026-10-01' AS DATE) GROUP BY p.name LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "producto": "Pollo entero de prueba",
    "cantidad_ajustada": "3.00"
  }
]
```

</details>

<details><summary>TEST-309 — EX=True, VES=0.98</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=0.98427600000000004 -->

**Pregunta**

¿Cuánto sumaron el debe y el haber de los asientos registrados en septiembre de 2026?

**SQL gold**

```sql
SELECT COALESCE(SUM(jed.debit), 0) AS total_debe, COALESCE(SUM(jed.credit), 0) AS total_haber FROM journal_entry je JOIN journal_entry_detail jed ON jed.entry_id = je.id WHERE je.status = TRUE AND je.entry_date >= DATE '2026-09-01' AND je.entry_date < DATE '2026-10-01' LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "total_debe": "14945.54",
    "total_haber": "14945.54"
  }
]
```

**SQL generada**

```sql
SELECT COALESCE(SUM(jed.debit), 0) AS total_debe, COALESCE(SUM(jed.credit), 0) AS total_haber FROM public.journal_entry AS je JOIN public.journal_entry_detail AS jed ON jed.entry_id = je.id WHERE (je.entry_date >= CAST('2026-09-01' AS DATE) AND je.entry_date < CAST('2026-10-01' AS DATE)) AND je.status = TRUE LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "total_debe": "14945.54",
    "total_haber": "14945.54"
  }
]
```

</details>

<details><summary>TEST-310 — EX=True, VES=0.84</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=0.83966799999999997 -->

**Pregunta**

¿Cuál fue el saldo neto por cuenta contable en septiembre de 2026?

**SQL gold**

```sql
SELECT aa.code, aa.name, SUM(jed.debit) - SUM(jed.credit) AS saldo FROM journal_entry je JOIN journal_entry_detail jed ON jed.entry_id = je.id JOIN accounting_account aa ON aa.id = jed.account_id WHERE je.status = TRUE AND je.entry_date >= DATE '2026-09-01' AND je.entry_date < DATE '2026-10-01' GROUP BY aa.id, aa.code, aa.name ORDER BY aa.code LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "code": "141",
    "name": "Adelantos de Remuneraciones al Personal",
    "saldo": "-450.00"
  },
  {
    "code": "4017",
    "name": "Impuesto a la Renta de Quinta Categoría por Pagar",
    "saldo": "-421.93"
  },
  {
    "code": "4031",
    "name": "EsSalud por Pagar",
    "saldo": "-1175.04"
  },
  {
    "code": "4032",
    "name": "ONP por Pagar",
    "saldo": "-396.50"
  },
  {
    "code": "407",
    "name": "Administradoras de Fondos de Pensiones (AFP) por Pagar",
    "saldo": "-1226.92"
  },
  {
    "code": "411",
    "name": "Remuneraciones por Pagar",
    "saldo": "-11080.65"
  },
  {
    "code": "461",
    "name": "Cuentas por Pagar Diversas - Terceros",
    "saldo": "-194.50"
  },
  {
    "code": "6211",
    "name": "Sueldos y Salarios",
    "saldo": "13576.00"
  },
  {
    "code": "6271",
    "name": "Régimen de Prestaciones de Salud (EsSalud)",
    "saldo": "1175.04"
  },
  {
    "code": "6274",
    "name": "Seguro de Vida Ley y otros Seguros del Personal",
    "saldo": "194.50"
  }
]
```

**SQL generada**

```sql
SELECT aa.code AS cuenta_codigo, aa.name AS cuenta_nombre, COALESCE(SUM(jed.debit), 0) - COALESCE(SUM(jed.credit), 0) AS saldo_neto FROM public.journal_entry AS je JOIN public.journal_entry_detail AS jed ON jed.entry_id = je.id JOIN public.accounting_account AS aa ON jed.account_id = aa.id WHERE (je.entry_date >= CAST('2026-09-01' AS DATE) AND je.entry_date < CAST('2026-10-01' AS DATE)) AND je.status = TRUE GROUP BY aa.code, aa.name ORDER BY cuenta_codigo LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "cuenta_codigo": "141",
    "cuenta_nombre": "Adelantos de Remuneraciones al Personal",
    "saldo_neto": "-450.00"
  },
  {
    "cuenta_codigo": "4017",
    "cuenta_nombre": "Impuesto a la Renta de Quinta Categoría por Pagar",
    "saldo_neto": "-421.93"
  },
  {
    "cuenta_codigo": "4031",
    "cuenta_nombre": "EsSalud por Pagar",
    "saldo_neto": "-1175.04"
  },
  {
    "cuenta_codigo": "4032",
    "cuenta_nombre": "ONP por Pagar",
    "saldo_neto": "-396.50"
  },
  {
    "cuenta_codigo": "407",
    "cuenta_nombre": "Administradoras de Fondos de Pensiones (AFP) por Pagar",
    "saldo_neto": "-1226.92"
  },
  {
    "cuenta_codigo": "411",
    "cuenta_nombre": "Remuneraciones por Pagar",
    "saldo_neto": "-11080.65"
  },
  {
    "cuenta_codigo": "461",
    "cuenta_nombre": "Cuentas por Pagar Diversas - Terceros",
    "saldo_neto": "-194.50"
  },
  {
    "cuenta_codigo": "6211",
    "cuenta_nombre": "Sueldos y Salarios",
    "saldo_neto": "13576.00"
  },
  {
    "cuenta_codigo": "6271",
    "cuenta_nombre": "Régimen de Prestaciones de Salud (EsSalud)",
    "saldo_neto": "1175.04"
  },
  {
    "cuenta_codigo": "6274",
    "cuenta_nombre": "Seguro de Vida Ley y otros Seguros del Personal",
    "saldo_neto": "194.50"
  }
]
```

</details>

<details><summary>TEST-311 — EX=True, VES=0.98</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=0.98297800000000002 -->

**Pregunta**

¿Cuántos asientos registrados hubo por diario en septiembre de 2026?

**SQL gold**

```sql
SELECT je.book, COUNT(*) AS total FROM journal_entry je WHERE je.status = TRUE AND je.entry_date >= DATE '2026-09-01' AND je.entry_date < DATE '2026-10-01' GROUP BY je.book ORDER BY total DESC LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "book": "Planillas",
    "total": 1
  }
]
```

**SQL generada**

```sql
SELECT je.book AS book, COUNT(*) AS total_asientos FROM public.journal_entry AS je WHERE (je.entry_date >= CAST('2026-09-01' AS DATE) AND je.entry_date < CAST('2026-10-01' AS DATE)) AND je.status = TRUE GROUP BY je.book LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "book": "Planillas",
    "total_asientos": "1"
  }
]
```

</details>

<details><summary>TEST-312 — EX=True, VES=1.00</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=1 -->

**Pregunta**

¿Qué asientos registrados no cuadraron entre debe y haber en septiembre de 2026? Indica el código, la fecha, el total al debe y el total al haber de cada asiento.

**SQL gold**

```sql
SELECT je.code, je.entry_date, SUM(jed.debit) AS total_debe, SUM(jed.credit) AS total_haber FROM journal_entry je JOIN journal_entry_detail jed ON jed.entry_id = je.id WHERE je.status = TRUE AND je.entry_date >= DATE '2026-09-01' AND je.entry_date < DATE '2026-10-01' GROUP BY je.id, je.code, je.entry_date HAVING ABS(SUM(jed.debit) - SUM(jed.credit)) > 0.01 ORDER BY je.entry_date DESC LIMIT 50
```

**Respuesta SQL gold**

```json
[]
```

**SQL generada**

```sql
SELECT je.code AS codigo, je.entry_date AS fecha, COALESCE(SUM(jed.debit), 0) AS total_debe, COALESCE(SUM(jed.credit), 0) AS total_haber FROM public.journal_entry AS je JOIN public.journal_entry_detail AS jed ON jed.entry_id = je.id WHERE (je.entry_date >= CAST('2026-09-01' AS DATE) AND je.entry_date < CAST('2026-10-01' AS DATE)) AND je.status = TRUE GROUP BY je.id, je.code, je.entry_date HAVING ABS(COALESCE(SUM(jed.debit), 0) - COALESCE(SUM(jed.credit), 0)) > 0.01 LIMIT 50
```

**Respuesta SQL generada**

```json
[]
```

</details>

<details><summary>TEST-313 — EX=True, VES=1.00</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=1 -->

**Pregunta**

¿Cuál fue el saldo neto del elemento contable 2 en septiembre de 2026?

**SQL gold**

```sql
SELECT COALESCE(SUM(jed.debit), 0) - COALESCE(SUM(jed.credit), 0) AS saldo FROM journal_entry je JOIN journal_entry_detail jed ON jed.entry_id = je.id JOIN accounting_account aa ON aa.id = jed.account_id WHERE je.status = TRUE AND aa.code LIKE '2%' AND je.entry_date >= DATE '2026-09-01' AND je.entry_date < DATE '2026-10-01' LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "saldo": "0"
  }
]
```

**SQL generada**

```sql
SELECT COALESCE(SUM(jed.debit), 0) - COALESCE(SUM(jed.credit), 0) AS saldo_neto FROM public.journal_entry_detail AS jed JOIN public.journal_entry AS je ON jed.entry_id = je.id JOIN public.accounting_account AS aa ON jed.account_id = aa.id WHERE (aa.code LIKE '2%' AND je.entry_date >= CAST('2026-09-01' AS DATE) AND je.entry_date < CAST('2026-10-01' AS DATE)) AND je.status = TRUE LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "saldo_neto": "0"
  }
]
```

</details>

<details><summary>TEST-314 — EX=True, VES=0.98</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=0.98429900000000004 -->

**Pregunta**

¿Cuánto sumaron el debe y el haber por tipo de cuenta en septiembre de 2026?

**SQL gold**

```sql
SELECT aa.type, SUM(jed.debit) AS total_debe, SUM(jed.credit) AS total_haber FROM journal_entry je JOIN journal_entry_detail jed ON jed.entry_id = je.id JOIN accounting_account aa ON aa.id = jed.account_id WHERE je.status = TRUE AND je.entry_date >= DATE '2026-09-01' AND je.entry_date < DATE '2026-10-01' GROUP BY aa.type ORDER BY aa.type LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "type": "Activo",
    "total_debe": "0.00",
    "total_haber": "450.00"
  },
  {
    "type": "Gasto",
    "total_debe": "14945.54",
    "total_haber": "0.00"
  },
  {
    "type": "Pasivo",
    "total_debe": "0.00",
    "total_haber": "14495.54"
  }
]
```

**SQL generada**

```sql
SELECT aa.type AS tipo, COALESCE(SUM(jed.debit), 0) AS total_debe, COALESCE(SUM(jed.credit), 0) AS total_haber FROM public.journal_entry_detail AS jed JOIN public.journal_entry AS je ON jed.entry_id = je.id JOIN public.accounting_account AS aa ON jed.account_id = aa.id WHERE (je.entry_date >= CAST('2026-09-01' AS DATE) AND je.entry_date < CAST('2026-10-01' AS DATE)) AND je.status = TRUE GROUP BY aa.type LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "tipo": "Activo",
    "total_debe": "0.00",
    "total_haber": "450.00"
  },
  {
    "tipo": "Gasto",
    "total_debe": "14945.54",
    "total_haber": "0.00"
  },
  {
    "tipo": "Pasivo",
    "total_debe": "0.00",
    "total_haber": "14495.54"
  }
]
```

</details>

<details><summary>TEST-315 — EX=True, VES=0.97</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=0.97226699999999999 -->

**Pregunta**

¿Cuántos periodos contables con estado abierto estuvieron vigentes en algún momento de septiembre de 2026?

**SQL gold**

```sql
SELECT COUNT(*) AS total FROM accounting_period ap WHERE ap.status = 'OPEN' AND ap.start_date < DATE '2026-10-01' AND ap.end_date >= DATE '2026-09-01' LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "total": 1
  }
]
```

**SQL generada**

```sql
SELECT COUNT(*) AS periodos_abiertos FROM public.accounting_period AS ap WHERE ap.status = 'OPEN' AND ap.start_date < CAST('2026-10-01' AS DATE) AND ap.end_date >= CAST('2026-09-01' AS DATE) LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "periodos_abiertos": "1"
  }
]
```

</details>

<details><summary>TEST-316 — EX=True, VES=1.00</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=1 -->

**Pregunta**

¿Cuál fue el importe total de los comprobantes emitidos en octubre de 2026?

**SQL gold**

```sql
SELECT COALESCE(SUM(si.total_amount), 0) AS total FROM sales_invoice si WHERE si.status = 'Issued' AND si.issued_at >= DATE '2026-10-01' AND si.issued_at < DATE '2026-11-01' LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "total": "571.20"
  }
]
```

**SQL generada**

```sql
SELECT COALESCE(SUM(si.total_amount), 0) AS total_importe FROM public.sales_invoice AS si WHERE si.issued_at >= CAST('2026-10-01' AS DATE) AND si.issued_at < CAST('2026-11-01' AS DATE) LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "total_importe": "571.20"
  }
]
```

</details>

<details><summary>TEST-317 — EX=True, VES=0.97</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=0.97303700000000004 -->

**Pregunta**

¿Cuánto se facturó por cada tipo de comprobante en octubre de 2026?

**SQL gold**

```sql
SELECT si.voucher_type, SUM(si.total_amount) AS total FROM sales_invoice si WHERE si.status = 'Issued' AND si.issued_at >= DATE '2026-10-01' AND si.issued_at < DATE '2026-11-01' GROUP BY si.voucher_type ORDER BY total DESC LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "voucher_type": "Boleta",
    "total": "486.30"
  },
  {
    "voucher_type": "Factura",
    "total": "84.90"
  }
]
```

**SQL generada**

```sql
SELECT si.voucher_type AS tipo_comprobante, SUM(si.total_amount) AS total_facturado FROM public.sales_invoice AS si WHERE si.issued_at >= CAST('2026-10-01' AS DATE) AND si.issued_at < CAST('2026-11-01' AS DATE) GROUP BY si.voucher_type LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "tipo_comprobante": "Factura",
    "total_facturado": "84.90"
  },
  {
    "tipo_comprobante": "Boleta",
    "total_facturado": "486.30"
  }
]
```

</details>

<details><summary>TEST-318 — EX=True, VES=0.98</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=0.979518 -->

**Pregunta**

¿Cuánto se cobró por cada medio de pago en octubre de 2026?

**SQL gold**

```sql
SELECT pt.name AS medio, SUM(sp.amount) AS total FROM sales_payment sp JOIN payment_type pt ON pt.id = sp.payment_type_id WHERE sp.paid_at >= DATE '2026-10-01' AND sp.paid_at < DATE '2026-11-01' GROUP BY pt.id, pt.name ORDER BY total DESC LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "medio": "Efectivo",
    "total": "249.20"
  },
  {
    "medio": "Tarjeta / POS",
    "total": "217.10"
  },
  {
    "medio": "Tarjeta",
    "total": "95.00"
  },
  {
    "medio": "Yape",
    "total": "9.90"
  }
]
```

**SQL generada**

```sql
SELECT pt.name AS medio_pago, COALESCE(SUM(sp.amount), 0) AS total_cobrado FROM public.sales_payment AS sp JOIN public.payment_type AS pt ON sp.payment_type_id = pt.id WHERE sp.paid_at >= CAST('2026-10-01 00:00:00' AS TIMESTAMP) AND sp.paid_at < CAST('2026-11-01 00:00:00' AS TIMESTAMP) GROUP BY pt.name ORDER BY total_cobrado DESC LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "medio_pago": "Efectivo",
    "total_cobrado": "249.20"
  },
  {
    "medio_pago": "Tarjeta / POS",
    "total_cobrado": "217.10"
  },
  {
    "medio_pago": "Tarjeta",
    "total_cobrado": "95.00"
  },
  {
    "medio_pago": "Yape",
    "total_cobrado": "9.90"
  }
]
```

</details>

<details><summary>TEST-319 — EX=True, VES=0.96</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=0.96466700000000005 -->

**Pregunta**

¿Cuántos pedidos cerrados para llevar hubo en octubre de 2026?

**SQL gold**

```sql
SELECT COUNT(*) AS total FROM sales_order so WHERE so.order_type = 'Llevar' AND so.status = 'Closed' AND so.ordered_at >= DATE '2026-10-01' AND so.ordered_at < DATE '2026-11-01' LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "total": 1
  }
]
```

**SQL generada**

```sql
SELECT COUNT(*) AS total_pedidos FROM public.sales_order AS so WHERE so.order_type = 'Llevar' AND so.status = 'Closed' AND so.ordered_at >= CAST('2026-10-01 00:00:00' AS TIMESTAMP) AND so.ordered_at < CAST('2026-11-01 00:00:00' AS TIMESTAMP) LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "total_pedidos": "1"
  }
]
```

</details>

<details><summary>TEST-320 — EX=False, VES=0.00</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=false ves=0 -->

**Pregunta**

¿Qué productos vendieron más unidades en pedidos cerrados durante octubre de 2026?

**SQL gold**

```sql
SELECT p.name, SUM(oi.quantity) AS unidades FROM sales_order so JOIN order_item oi ON oi.order_id = so.id JOIN product p ON p.id = oi.product_id WHERE so.status = 'Closed' AND p.sellable = TRUE AND so.ordered_at >= DATE '2026-10-01' AND so.ordered_at < DATE '2026-11-01' GROUP BY p.id, p.name ORDER BY unidades DESC LIMIT 5
```

**Respuesta SQL gold**

```json
[
  {
    "name": "1/4 Pollo a la Brasa",
    "unidades": 11
  },
  {
    "name": "Agua Mineral 600ml",
    "unidades": 4
  },
  {
    "name": "Pollo a la brasa de prueba",
    "unidades": 3
  },
  {
    "name": "Coca Cola 1.5L",
    "unidades": 2
  },
  {
    "name": "1/2 Pollo a la Brasa",
    "unidades": 2
  }
]
```

**SQL generada**

```sql
SELECT p.name AS producto, SUM(oi.quantity) AS unidades_vendidas FROM public.sales_order AS so JOIN public.order_item AS oi ON oi.order_id = so.id JOIN public.product AS p ON p.id = oi.product_id WHERE so.status = 'Closed' AND so.ordered_at >= CAST('2026-10-01' AS DATE) AND so.ordered_at < CAST('2026-11-01' AS DATE) GROUP BY p.name ORDER BY unidades_vendidas DESC LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "producto": "1/4 Pollo a la Brasa",
    "unidades_vendidas": "11"
  },
  {
    "producto": "Agua Mineral 600ml",
    "unidades_vendidas": "4"
  },
  {
    "producto": "Pollo a la brasa de prueba",
    "unidades_vendidas": "3"
  },
  {
    "producto": "1/2 Pollo a la Brasa",
    "unidades_vendidas": "2"
  },
  {
    "producto": "Coca Cola 1.5L",
    "unidades_vendidas": "2"
  },
  {
    "producto": "Jarra de Maracuyá 1L",
    "unidades_vendidas": "1"
  },
  {
    "producto": "Inca Kola 1.5L",
    "unidades_vendidas": "1"
  },
  {
    "producto": "Mostrito Especial",
    "unidades_vendidas": "1"
  }
]
```

</details>

<details><summary>TEST-321 — EX=True, VES=0.99</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=0.98920300000000005 -->

**Pregunta**

¿Cuál fue el total vendido por canal de pedido en octubre de 2026?

**SQL gold**

```sql
SELECT so.order_type, SUM(oi.subtotal) AS total FROM sales_order so JOIN order_item oi ON oi.order_id = so.id WHERE so.status = 'Closed' AND so.ordered_at >= DATE '2026-10-01' AND so.ordered_at < DATE '2026-11-01' GROUP BY so.order_type ORDER BY total DESC LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "order_type": "Mesa",
    "total": "516.20"
  },
  {
    "order_type": "Llevar",
    "total": "55.00"
  }
]
```

**SQL generada**

```sql
SELECT so.order_type AS canal, COALESCE(SUM(si.total_amount), 0) AS total_vendido FROM public.sales_invoice AS si JOIN public.sales_order AS so ON si.order_id = so.id WHERE si.issued_at >= CAST('2026-10-01' AS DATE) AND si.issued_at < CAST('2026-11-01' AS DATE) GROUP BY so.order_type LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "canal": "Llevar",
    "total_vendido": "55.00"
  },
  {
    "canal": "Mesa",
    "total_vendido": "516.20"
  }
]
```

</details>

<details><summary>TEST-322 — EX=True, VES=1.00</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=1 -->

**Pregunta**

¿Cuántos pedidos cerrados se atendieron en cada mesa durante octubre de 2026?

**SQL gold**

```sql
SELECT dt.number AS mesa, COUNT(DISTINCT so.id) AS pedidos FROM sales_order so JOIN order_table ot ON ot.order_id = so.id JOIN dining_table dt ON dt.id = ot.table_id WHERE so.status = 'Closed' AND so.order_type = 'Mesa' AND so.ordered_at >= DATE '2026-10-01' AND so.ordered_at < DATE '2026-11-01' GROUP BY dt.id, dt.number ORDER BY dt.number LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "mesa": 1,
    "pedidos": 5
  },
  {
    "mesa": 2,
    "pedidos": 3
  },
  {
    "mesa": 3,
    "pedidos": 1
  },
  {
    "mesa": 4,
    "pedidos": 1
  },
  {
    "mesa": 99,
    "pedidos": 1
  }
]
```

**SQL generada**

```sql
SELECT dt.number AS mesa, COUNT(*) AS pedidos_cerrados FROM public.sales_order AS so JOIN public.order_table AS ot ON ot.order_id = so.id JOIN public.dining_table AS dt ON dt.id = ot.table_id WHERE so.status = 'Closed' AND so.ordered_at >= CAST('2026-10-01' AS DATE) AND so.ordered_at < CAST('2026-11-01' AS DATE) GROUP BY dt.number ORDER BY mesa LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "mesa": "1",
    "pedidos_cerrados": "5"
  },
  {
    "mesa": "2",
    "pedidos_cerrados": "3"
  },
  {
    "mesa": "3",
    "pedidos_cerrados": "1"
  },
  {
    "mesa": "4",
    "pedidos_cerrados": "1"
  },
  {
    "mesa": "99",
    "pedidos_cerrados": "1"
  }
]
```

</details>

<details><summary>TEST-323 — EX=False, VES=0.00</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=false ves=0 -->

**Pregunta**

¿Cuál fue el total de facturas de compra activas en octubre de 2026?

**SQL gold**

```sql
SELECT COALESCE(SUM(pi.total_amount), 0) AS total FROM purchase_invoice pi WHERE pi.active = TRUE AND pi.issued_at >= DATE '2026-10-01' AND pi.issued_at < DATE '2026-11-01' LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "total": "2129.01"
  }
]
```

**SQL generada**

```sql
SELECT COUNT(*) AS total_facturas FROM public.purchase_invoice AS pi WHERE pi.active = TRUE AND pi.issued_at >= CAST('2026-10-01' AS DATE) AND pi.issued_at < CAST('2026-11-01' AS DATE) LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "total_facturas": "15"
  }
]
```

</details>

<details><summary>TEST-324 — EX=True, VES=0.95</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=0.94968600000000003 -->

**Pregunta**

¿Cuánto se compró a cada proveedor en octubre de 2026?

**SQL gold**

```sql
SELECT s.business_name AS proveedor, SUM(pi.total_amount) AS total FROM purchase_invoice pi JOIN supplier s ON s.id = pi.supplier_id WHERE pi.active = TRUE AND pi.issued_at >= DATE '2026-10-01' AND pi.issued_at < DATE '2026-11-01' GROUP BY s.id, s.business_name ORDER BY total DESC LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "proveedor": "COMPAÑIA FOOD RETAIL S.A.C.",
    "total": "1356.17"
  },
  {
    "proveedor": "PONCE EVANGELISTA, RENZO DANIEL",
    "total": "285.00"
  },
  {
    "proveedor": "Avícola Buen Sabor de Prueba",
    "total": "236.00"
  },
  {
    "proveedor": "AGRICOLA CERRO PRIETO S.A.",
    "total": "225.88"
  },
  {
    "proveedor": "PUESCAS PINGO, MANUEL ARMANDO",
    "total": "25.96"
  }
]
```

**SQL generada**

```sql
SELECT s.business_name AS proveedor, COALESCE(SUM(pi.total_amount), 0) AS total_comprado FROM public.purchase_invoice AS pi JOIN public.supplier AS s ON pi.supplier_id = s.id WHERE pi.issued_at >= CAST('2026-10-01' AS DATE) AND pi.issued_at < CAST('2026-11-01' AS DATE) AND pi.active = TRUE GROUP BY s.business_name ORDER BY total_comprado DESC LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "proveedor": "COMPAÑIA FOOD RETAIL S.A.C.",
    "total_comprado": "1356.17"
  },
  {
    "proveedor": "PONCE EVANGELISTA, RENZO DANIEL",
    "total_comprado": "285.00"
  },
  {
    "proveedor": "Avícola Buen Sabor de Prueba",
    "total_comprado": "236.00"
  },
  {
    "proveedor": "AGRICOLA CERRO PRIETO S.A.",
    "total_comprado": "225.88"
  },
  {
    "proveedor": "PUESCAS PINGO, MANUEL ARMANDO",
    "total_comprado": "25.96"
  }
]
```

</details>

<details><summary>TEST-325 — EX=True, VES=0.49</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=0.48943700000000001 -->

**Pregunta**

¿Cuánto se pagó por cada medio de pago a proveedores en octubre de 2026?

**SQL gold**

```sql
SELECT pt.name AS medio, SUM(pp.amount) AS total FROM purchase_payment pp JOIN payment_type pt ON pt.id = pp.payment_type_id WHERE pp.paid_at >= DATE '2026-10-01' AND pp.paid_at < DATE '2026-11-01' GROUP BY pt.id, pt.name ORDER BY total DESC LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "medio": "Efectivo",
    "total": "1759.91"
  },
  {
    "medio": "Transferencia",
    "total": "150.00"
  },
  {
    "medio": "Yape",
    "total": "64.00"
  },
  {
    "medio": "Plin",
    "total": "5.00"
  }
]
```

**SQL generada**

```sql
SELECT pt.name AS medio_pago, COALESCE(SUM(pp.amount), 0) AS total_pagado FROM public.purchase_payment AS pp JOIN public.purchase_invoice AS pi ON pp.purchase_invoice_id = pi.id JOIN public.payment_type AS pt ON pp.payment_type_id = pt.id WHERE pi.issued_at >= CAST('2026-10-01' AS DATE) AND pi.issued_at < CAST('2026-11-01' AS DATE) GROUP BY pt.name LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "medio_pago": "Yape",
    "total_pagado": "64.00"
  },
  {
    "medio_pago": "Plin",
    "total_pagado": "5.00"
  },
  {
    "medio_pago": "Efectivo",
    "total_pagado": "1759.91"
  },
  {
    "medio_pago": "Transferencia",
    "total_pagado": "150.00"
  }
]
```

</details>

<details><summary>TEST-326 — EX=True, VES=0.97</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=0.97148500000000004 -->

**Pregunta**

¿Cuánto se gastó por categoría en compras informales durante octubre de 2026?

**SQL gold**

```sql
SELECT ip.expense_category, SUM(ip.amount_paid) AS total FROM informal_purchase ip WHERE ip.annulled = FALSE AND ip.date >= DATE '2026-10-01' AND ip.date < DATE '2026-11-01' GROUP BY ip.expense_category ORDER BY total DESC LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "expense_category": "EventServices",
    "total": "300.00"
  },
  {
    "expense_category": "CleaningSupplies",
    "total": "38.00"
  },
  {
    "expense_category": null,
    "total": "5.00"
  }
]
```

**SQL generada**

```sql
SELECT ip.expense_category AS expense_category, COALESCE(SUM(ip.amount_paid), 0) AS total_gasto FROM public.informal_purchase AS ip WHERE ip.date >= CAST('2026-10-01' AS DATE) AND ip.date < CAST('2026-11-01' AS DATE) AND ip.annulled = FALSE GROUP BY ip.expense_category LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "expense_category": "EventServices",
    "total_gasto": "300.00"
  },
  {
    "expense_category": "CleaningSupplies",
    "total_gasto": "38.00"
  },
  {
    "expense_category": null,
    "total_gasto": "5.00"
  }
]
```

</details>

<details><summary>TEST-327 — EX=True, VES=1.00</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=1 -->

**Pregunta**

¿Cuántas órdenes de compra hubo por estado en octubre de 2026?

**SQL gold**

```sql
SELECT po.status, COUNT(*) AS total FROM purchase_order po WHERE po.issued_at >= DATE '2026-10-01' AND po.issued_at < DATE '2026-11-01' GROUP BY po.status ORDER BY total DESC LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "status": "FullyReceived",
    "total": 15
  },
  {
    "status": "Pending",
    "total": 1
  }
]
```

**SQL generada**

```sql
SELECT po.status AS status, COUNT(*) AS total FROM public.purchase_order AS po WHERE po.issued_at >= CAST('2026-10-01' AS DATE) AND po.issued_at < CAST('2026-11-01' AS DATE) GROUP BY po.status LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "status": "FullyReceived",
    "total": "15"
  },
  {
    "status": "Pending",
    "total": "1"
  }
]
```

</details>

<details><summary>TEST-328 — EX=True, VES=1.00</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=1 -->

**Pregunta**

¿Cuántas unidades recibidas hubo por producto en órdenes de compra de octubre de 2026?

**SQL gold**

```sql
SELECT p.name, SUM(poi.quantity_received) AS unidades FROM purchase_order po JOIN purchase_order_item poi ON poi.purchase_order_id = po.id JOIN product p ON p.id = poi.product_id WHERE po.issued_at >= DATE '2026-10-01' AND po.issued_at < DATE '2026-11-01' GROUP BY p.id, p.name ORDER BY unidades DESC LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "name": "Pollo entero",
    "unidades": "72.00"
  },
  {
    "name": "Presas de pollo",
    "unidades": "22.00"
  },
  {
    "name": "Pollo entero de prueba",
    "unidades": "20.00"
  },
  {
    "name": "Papa",
    "unidades": "20.00"
  },
  {
    "name": "1 Pollo a la Brasa Entero",
    "unidades": "1.00"
  }
]
```

**SQL generada**

```sql
SELECT p.id AS product_id, p.name AS product_name, COALESCE(SUM(poi.quantity_received), 0) AS unidades_recibidas FROM public.purchase_order AS po JOIN public.purchase_order_item AS poi ON poi.purchase_order_id = po.id JOIN public.product AS p ON p.id = poi.product_id WHERE po.issued_at >= CAST('2026-10-01' AS DATE) AND po.issued_at < CAST('2026-11-01' AS DATE) GROUP BY p.id, p.name LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "product_id": "21",
    "product_name": "Pollo entero de prueba",
    "unidades_recibidas": "20.00"
  },
  {
    "product_id": "9",
    "product_name": "1 Pollo a la Brasa Entero",
    "unidades_recibidas": "1.00"
  },
  {
    "product_id": "1",
    "product_name": "Pollo entero",
    "unidades_recibidas": "72.00"
  },
  {
    "product_id": "5",
    "product_name": "Papa",
    "unidades_recibidas": "20.00"
  },
  {
    "product_id": "2",
    "product_name": "Presas de pollo",
    "unidades_recibidas": "22.00"
  }
]
```

</details>

<details><summary>TEST-329 — EX=False, VES=0.00</summary>

<!-- sql-agent-case exact=false succeeded=false accuracy=false ves=0 -->

**Pregunta**

¿Qué facturas de compra activas tienen saldo pendiente en octubre de 2026? Indica el proveedor, la serie, el número y el saldo pendiente de cada factura.

**SQL gold**

```sql
SELECT s.business_name AS proveedor, pi.series, pi.number, pi.total_amount - COALESCE(SUM(pp.amount), 0) AS saldo_pendiente FROM purchase_invoice pi JOIN supplier s ON s.id = pi.supplier_id LEFT JOIN purchase_payment pp ON pp.purchase_invoice_id = pi.id WHERE pi.active = TRUE AND pi.issued_at >= DATE '2026-10-01' AND pi.issued_at < DATE '2026-11-01' GROUP BY s.id, s.business_name, pi.id, pi.series, pi.number, pi.total_amount HAVING pi.total_amount - COALESCE(SUM(pp.amount), 0) > 0 ORDER BY saldo_pendiente DESC LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "proveedor": "Avícola Buen Sabor de Prueba",
    "series": "F026",
    "number": 990010,
    "saldo_pendiente": "136.00"
  },
  {
    "proveedor": "COMPAÑIA FOOD RETAIL S.A.C.",
    "series": "F002",
    "number": 34123423,
    "saldo_pendiente": "11.10"
  },
  {
    "proveedor": "PONCE EVANGELISTA, RENZO DANIEL",
    "series": "F003",
    "number": 42345234,
    "saldo_pendiente": "3.00"
  }
]
```

**SQL generada**

```sql
[SIN SQL]
```

**Respuesta SQL generada**

```json
[NO EJECUTADA]
```

</details>

<details><summary>TEST-330 — EX=True, VES=0.98</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=0.98157000000000005 -->

**Pregunta**

¿Cuál fue el total de egresos de caja en octubre de 2026?

**SQL gold**

```sql
SELECT COALESCE(SUM(cm.amount), 0) AS total FROM cash_movement cm WHERE cm.type = 'EXPENSE' AND cm.created_at >= DATE '2026-10-01' AND cm.created_at < DATE '2026-11-01' LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "total": "45.00"
  }
]
```

**SQL generada**

```sql
SELECT SUM(cm.amount) AS total_egresos FROM public.cash_movement AS cm WHERE cm.type = 'EXPENSE' AND cm.created_at >= CAST('2026-10-01' AS DATE) AND cm.created_at < CAST('2026-11-01' AS DATE) LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "total_egresos": "45.00"
  }
]
```

</details>

<details><summary>TEST-331 — EX=False, VES=0.00</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=false ves=0 -->

**Pregunta**

¿Cuál fue el total de ingresos registrados en caja en octubre de 2026?

**SQL gold**

```sql
SELECT COALESCE(SUM(cm.amount), 0) AS total FROM cash_movement cm WHERE cm.type = 'INCOME' AND cm.created_at >= DATE '2026-10-01' AND cm.created_at < DATE '2026-11-01' LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "total": "120.00"
  }
]
```

**SQL generada**

```sql
SELECT COALESCE(SUM(cs.total_sales), 0) AS total_ingresos FROM public.cash_session AS cs WHERE cs.opened_at >= CAST('2026-10-01' AS DATE) AND cs.opened_at < CAST('2026-11-01' AS DATE) LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "total_ingresos": "1676.20"
  }
]
```

</details>

<details><summary>TEST-332 — EX=True, VES=0.99</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=0.98802599999999996 -->

**Pregunta**

¿Cuántas sesiones cerradas tuvo cada caja durante octubre de 2026?

**SQL gold**

```sql
SELECT cr.name AS caja, COUNT(*) AS sesiones FROM cash_session cs JOIN cash_register cr ON cr.id = cs.cash_register_id WHERE cs.status = 'CLOSED' AND cs.closed_at >= DATE '2026-10-01' AND cs.closed_at < DATE '2026-11-01' GROUP BY cr.id, cr.name ORDER BY sesiones DESC LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "caja": "Caja Principal - Salón",
    "sesiones": 1
  },
  {
    "caja": "Caja de Prueba",
    "sesiones": 1
  }
]
```

**SQL generada**

```sql
SELECT cr.name AS caja, COUNT(cs.id) AS sesiones_cerradas FROM public.cash_session AS cs JOIN public.cash_register AS cr ON cs.cash_register_id = cr.id WHERE cs.status = 'CLOSED' AND cs.closed_at >= CAST('2026-10-01' AS DATE) AND cs.closed_at < CAST('2026-11-01' AS DATE) GROUP BY cr.name ORDER BY caja LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "caja": "Caja Principal - Salón",
    "sesiones_cerradas": "1"
  },
  {
    "caja": "Caja de Prueba",
    "sesiones_cerradas": "1"
  }
]
```

</details>

<details><summary>TEST-333 — EX=True, VES=0.99</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=0.99390199999999995 -->

**Pregunta**

¿Cuánto se registró en ventas en efectivo y otros medios, desglosado por caja, en las sesiones cerradas durante octubre de 2026?

**SQL gold**

```sql
SELECT cr.name AS caja, SUM(cs.sales_cash) AS ventas_efectivo, SUM(cs.sales_other) AS ventas_otros FROM cash_session cs JOIN cash_register cr ON cr.id = cs.cash_register_id WHERE cs.status = 'CLOSED' AND cs.closed_at >= DATE '2026-10-01' AND cs.closed_at < DATE '2026-11-01' GROUP BY cr.id, cr.name ORDER BY caja LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "caja": "Caja Principal - Salón",
    "ventas_efectivo": "50.00",
    "ventas_otros": "9.90"
  },
  {
    "caja": "Caja de Prueba",
    "ventas_efectivo": "850.00",
    "ventas_otros": "420.00"
  }
]
```

**SQL generada**

```sql
SELECT cr.name AS caja, COALESCE(SUM(cs.sales_cash), 0) AS ventas_efectivo, COALESCE(SUM(cs.sales_other), 0) AS ventas_otros FROM public.cash_session AS cs JOIN public.cash_register AS cr ON cs.cash_register_id = cr.id WHERE cs.status = 'CLOSED' AND cs.closed_at >= CAST('2026-10-01' AS DATE) AND cs.closed_at < CAST('2026-11-01' AS DATE) GROUP BY cr.name ORDER BY caja LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "caja": "Caja Principal - Salón",
    "ventas_efectivo": "50.00",
    "ventas_otros": "9.90"
  },
  {
    "caja": "Caja de Prueba",
    "ventas_efectivo": "850.00",
    "ventas_otros": "420.00"
  }
]
```

</details>

<details><summary>TEST-334 — EX=True, VES=1.00</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=1 -->

**Pregunta**

¿Cuál fue la suma de las diferencias de cierre de las sesiones cerradas en octubre de 2026?

**SQL gold**

```sql
SELECT COALESCE(SUM(cs.difference), 0) AS diferencia FROM cash_session cs WHERE cs.status = 'CLOSED' AND cs.closed_at >= DATE '2026-10-01' AND cs.closed_at < DATE '2026-11-01' LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "diferencia": "-5.00"
  }
]
```

**SQL generada**

```sql
SELECT COALESCE(SUM(cs.difference), 0) AS suma_diferencias FROM public.cash_session AS cs WHERE cs.status = 'CLOSED' AND cs.closed_at >= CAST('2026-10-01' AS DATE) AND cs.closed_at < CAST('2026-11-01' AS DATE) LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "suma_diferencias": "-5.00"
  }
]
```

</details>

<details><summary>TEST-335 — EX=True, VES=1.00</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=0.99721300000000002 -->

**Pregunta**

¿Cuánto dinero se movió por tipo de movimiento de caja en octubre de 2026?

**SQL gold**

```sql
SELECT cm.type, SUM(cm.amount) AS total FROM cash_movement cm WHERE cm.created_at >= DATE '2026-10-01' AND cm.created_at < DATE '2026-11-01' GROUP BY cm.type ORDER BY total DESC LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "type": "INCOME",
    "total": "120.00"
  },
  {
    "type": "EXPENSE",
    "total": "45.00"
  }
]
```

**SQL generada**

```sql
SELECT cm.type AS type, SUM(cm.amount) AS total_amount FROM public.cash_movement AS cm JOIN public.cash_session AS cs ON cm.session_id = cs.id WHERE cm.created_at >= CAST('2026-10-01' AS DATE) AND cm.created_at < CAST('2026-11-01' AS DATE) GROUP BY cm.type LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "type": "INCOME",
    "total_amount": "120.00"
  },
  {
    "type": "EXPENSE",
    "total_amount": "45.00"
  }
]
```

</details>

<details><summary>TEST-336 — EX=True, VES=1.00</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=1 -->

**Pregunta**

¿Cuál fue el importe de los egresos manuales de caja, desglosado por caja registradora, en octubre de 2026?

**SQL gold**

```sql
SELECT cr.name AS caja, SUM(cm.amount) AS egresos FROM cash_movement cm JOIN cash_session cs ON cs.id = cm.session_id JOIN cash_register cr ON cr.id = cs.cash_register_id WHERE cm.type = 'EXPENSE' AND cm.created_at >= DATE '2026-10-01' AND cm.created_at < DATE '2026-11-01' GROUP BY cr.id, cr.name ORDER BY egresos DESC LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "caja": "Caja de Prueba",
    "egresos": "45.00"
  }
]
```

**SQL generada**

```sql
SELECT cr.name AS caja_registradora, COALESCE(SUM(cm.amount), 0) AS total_egresos_manual FROM public.cash_movement AS cm JOIN public.cash_session AS cs ON cm.session_id = cs.id JOIN public.cash_register AS cr ON cs.cash_register_id = cr.id WHERE cm.type = 'EXPENSE' AND cm.created_at >= CAST('2026-10-01' AS DATE) AND cm.created_at < CAST('2026-11-01' AS DATE) GROUP BY cr.name ORDER BY caja_registradora LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "caja_registradora": "Caja de Prueba",
    "total_egresos_manual": "45.00"
  }
]
```

</details>

<details><summary>TEST-337 — EX=True, VES=1.00</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=1 -->

**Pregunta**

¿Cuántos movimientos y qué cantidad hubo por tipo de movimiento de inventario en octubre de 2026?

**SQL gold**

```sql
SELECT im.movement_type, COUNT(*) AS movimientos, SUM(im.quantity) AS cantidad FROM inventory_movement im WHERE im.moved_at >= DATE '2026-10-01' AND im.moved_at < DATE '2026-11-01' GROUP BY im.movement_type ORDER BY movimientos DESC LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "movement_type": "Purchase",
    "movimientos": 17,
    "cantidad": "135.00"
  },
  {
    "movement_type": "InformalPurchase",
    "movimientos": 7,
    "cantidad": "1.00"
  },
  {
    "movement_type": "Sale",
    "movimientos": 6,
    "cantidad": "7.00"
  },
  {
    "movement_type": "TransformationIn",
    "movimientos": 4,
    "cantidad": "65.00"
  },
  {
    "movement_type": "TransformationOut",
    "movimientos": 4,
    "cantidad": "16.00"
  },
  {
    "movement_type": "Adjustment",
    "movimientos": 3,
    "cantidad": "-42.00"
  },
  {
    "movement_type": "Shrinkage",
    "movimientos": 1,
    "cantidad": "1.00"
  }
]
```

**SQL generada**

```sql
SELECT im.movement_type AS tipo_movimiento, COUNT(*) AS total_movimientos, COALESCE(SUM(im.quantity), 0) AS cantidad_total FROM public.inventory_movement AS im WHERE im.moved_at >= CAST('2026-10-01' AS DATE) AND im.moved_at < CAST('2026-11-01' AS DATE) GROUP BY im.movement_type LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "tipo_movimiento": "Sale",
    "total_movimientos": "6",
    "cantidad_total": "7.00"
  },
  {
    "tipo_movimiento": "InformalPurchase",
    "total_movimientos": "7",
    "cantidad_total": "1.00"
  },
  {
    "tipo_movimiento": "Shrinkage",
    "total_movimientos": "1",
    "cantidad_total": "1.00"
  },
  {
    "tipo_movimiento": "TransformationIn",
    "total_movimientos": "4",
    "cantidad_total": "65.00"
  },
  {
    "tipo_movimiento": "Adjustment",
    "total_movimientos": "3",
    "cantidad_total": "-42.00"
  },
  {
    "tipo_movimiento": "TransformationOut",
    "total_movimientos": "4",
    "cantidad_total": "16.00"
  },
  {
    "tipo_movimiento": "Purchase",
    "total_movimientos": "17",
    "cantidad_total": "135.00"
  }
]
```

</details>

<details><summary>TEST-338 — EX=True, VES=0.98</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=0.97948000000000002 -->

**Pregunta**

¿Qué productos tuvieron salidas por venta y cuántas unidades en octubre de 2026?

**SQL gold**

```sql
SELECT p.name, SUM(im.quantity) AS cantidad FROM inventory_movement im JOIN product p ON p.id = im.product_id WHERE im.movement_type = 'Sale' AND im.moved_at >= DATE '2026-10-01' AND im.moved_at < DATE '2026-11-01' GROUP BY p.id, p.name ORDER BY cantidad DESC LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "name": "Agua Mineral 600ml",
    "cantidad": "4.00"
  },
  {
    "name": "Pollo a la brasa de prueba",
    "cantidad": "2.00"
  },
  {
    "name": "1 Pollo a la Brasa Entero",
    "cantidad": "1.00"
  }
]
```

**SQL generada**

```sql
SELECT p.name AS producto, COALESCE(SUM(im.quantity), 0) AS unidades_vendidas FROM public.inventory_movement AS im JOIN public.product AS p ON im.product_id = p.id WHERE im.movement_type = 'Sale' AND im.moved_at >= CAST('2026-10-01' AS DATE) AND im.moved_at < CAST('2026-11-01' AS DATE) GROUP BY p.name ORDER BY unidades_vendidas DESC LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "producto": "Agua Mineral 600ml",
    "unidades_vendidas": "4.00"
  },
  {
    "producto": "Pollo a la brasa de prueba",
    "unidades_vendidas": "2.00"
  },
  {
    "producto": "1 Pollo a la Brasa Entero",
    "unidades_vendidas": "1.00"
  }
]
```

</details>

<details><summary>TEST-339 — EX=True, VES=0.99</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=0.989653 -->

**Pregunta**

¿Qué productos tuvieron mermas y qué cantidad en octubre de 2026?

**SQL gold**

```sql
SELECT p.name, SUM(im.quantity) AS cantidad FROM inventory_movement im JOIN product p ON p.id = im.product_id WHERE im.movement_type = 'Shrinkage' AND im.moved_at >= DATE '2026-10-01' AND im.moved_at < DATE '2026-11-01' GROUP BY p.id, p.name ORDER BY cantidad DESC LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "name": "Pollo entero de prueba",
    "cantidad": "1.00"
  }
]
```

**SQL generada**

```sql
SELECT p.name AS producto, COALESCE(SUM(im.quantity), 0) AS cantidad_merma FROM public.inventory_movement AS im JOIN public.product AS p ON im.product_id = p.id WHERE im.movement_type = 'Shrinkage' AND im.moved_at >= CAST('2026-10-01' AS DATE) AND im.moved_at < CAST('2026-11-01' AS DATE) GROUP BY p.name ORDER BY cantidad_merma DESC LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "producto": "Pollo entero de prueba",
    "cantidad_merma": "1.00"
  }
]
```

</details>

<details><summary>TEST-340 — EX=True, VES=1.00</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=1 -->

**Pregunta**

¿Qué insumos ingresaron por compras y en qué cantidad durante octubre de 2026?

**SQL gold**

```sql
SELECT p.name, SUM(im.quantity) AS cantidad FROM inventory_movement im JOIN product p ON p.id = im.product_id WHERE im.movement_type = 'Purchase' AND im.moved_at >= DATE '2026-10-01' AND im.moved_at < DATE '2026-11-01' GROUP BY p.id, p.name ORDER BY cantidad DESC LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "name": "Pollo entero",
    "cantidad": "72.00"
  },
  {
    "name": "Presas de pollo",
    "cantidad": "22.00"
  },
  {
    "name": "Papa",
    "cantidad": "20.00"
  },
  {
    "name": "Pollo entero de prueba",
    "cantidad": "20.00"
  },
  {
    "name": "1 Pollo a la Brasa Entero",
    "cantidad": "1.00"
  }
]
```

**SQL generada**

```sql
SELECT p.name AS insumo, COALESCE(SUM(im.quantity), 0) AS cantidad FROM public.inventory_movement AS im JOIN public.product AS p ON im.product_id = p.id WHERE im.movement_type = 'Purchase' AND im.moved_at >= CAST('2026-10-01' AS DATE) AND im.moved_at < CAST('2026-11-01' AS DATE) GROUP BY p.name ORDER BY cantidad DESC LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "insumo": "Pollo entero",
    "cantidad": "72.00"
  },
  {
    "insumo": "Presas de pollo",
    "cantidad": "22.00"
  },
  {
    "insumo": "Pollo entero de prueba",
    "cantidad": "20.00"
  },
  {
    "insumo": "Papa",
    "cantidad": "20.00"
  },
  {
    "insumo": "1 Pollo a la Brasa Entero",
    "cantidad": "1.00"
  }
]
```

</details>

<details><summary>TEST-341 — EX=True, VES=1.00</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=1 -->

**Pregunta**

¿Cuántas transformaciones no anuladas hubo en octubre de 2026?

**SQL gold**

```sql
SELECT COUNT(*) AS total FROM transformation t WHERE t.annulled = FALSE AND t.date >= DATE '2026-10-01' AND t.date < DATE '2026-11-01' LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "total": 3
  }
]
```

**SQL generada**

```sql
SELECT COUNT(*) AS total_transformaciones FROM public.transformation AS t WHERE t.annulled = FALSE AND t.date >= CAST('2026-10-01' AS DATE) AND t.date < CAST('2026-11-01' AS DATE) LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "total_transformaciones": "3"
  }
]
```

</details>

<details><summary>TEST-342 — EX=True, VES=0.99</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=0.98953500000000005 -->

**Pregunta**

¿Qué cantidades de tipo Consumo y Producido hubo en transformaciones no anuladas durante octubre de 2026?

**SQL gold**

```sql
SELECT ti.item_type, SUM(ti.quantity) AS cantidad FROM transformation t JOIN transformation_item ti ON ti.transformation_id = t.id WHERE t.annulled = FALSE AND t.date >= DATE '2026-10-01' AND t.date < DATE '2026-11-01' GROUP BY ti.item_type ORDER BY ti.item_type LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "item_type": "Consumo",
    "cantidad": "12.00"
  },
  {
    "item_type": "Producido",
    "cantidad": "58.00"
  }
]
```

**SQL generada**

```sql
SELECT ti.item_type AS tipo, SUM(ti.quantity) AS total_cantidad FROM public.transformation_item AS ti JOIN public.transformation AS t ON ti.transformation_id = t.id WHERE t.annulled = FALSE AND t.date >= CAST('2026-10-01' AS DATE) AND t.date < CAST('2026-11-01' AS DATE) AND ti.item_type IN ('Consumo', 'Producido') GROUP BY ti.item_type LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "tipo": "Consumo",
    "total_cantidad": "12.00"
  },
  {
    "tipo": "Producido",
    "total_cantidad": "58.00"
  }
]
```

</details>

<details><summary>TEST-343 — EX=True, VES=0.94</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=0.93864199999999998 -->

**Pregunta**

¿Qué productos tuvieron ajustes de inventario y en qué cantidad en octubre de 2026?

**SQL gold**

```sql
SELECT p.name, SUM(im.quantity) AS cantidad FROM inventory_movement im JOIN product p ON p.id = im.product_id WHERE im.movement_type = 'Adjustment' AND im.moved_at >= DATE '2026-10-01' AND im.moved_at < DATE '2026-11-01' GROUP BY p.id, p.name ORDER BY cantidad DESC LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "name": "Agua Mineral 600ml",
    "cantidad": "5.00"
  },
  {
    "name": "Pollo entero de prueba",
    "cantidad": "3.00"
  },
  {
    "name": "Presas de pollo",
    "cantidad": "-50.00"
  }
]
```

**SQL generada**

```sql
SELECT p.name AS producto, im.quantity AS cantidad FROM public.inventory_movement AS im JOIN public.product AS p ON im.product_id = p.id WHERE im.movement_type = 'Adjustment' AND im.moved_at >= CAST('2026-10-01' AS DATE) AND im.moved_at < CAST('2026-11-01' AS DATE) LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "producto": "Presas de pollo",
    "cantidad": "-50.00"
  },
  {
    "producto": "Pollo entero de prueba",
    "cantidad": "3.00"
  },
  {
    "producto": "Agua Mineral 600ml",
    "cantidad": "5.00"
  }
]
```

</details>

<details><summary>TEST-344 — EX=True, VES=1.00</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=1 -->

**Pregunta**

¿Cuánto sumaron el debe y el haber de los asientos registrados en octubre de 2026?

**SQL gold**

```sql
SELECT COALESCE(SUM(jed.debit), 0) AS total_debe, COALESCE(SUM(jed.credit), 0) AS total_haber FROM journal_entry je JOIN journal_entry_detail jed ON jed.entry_id = je.id WHERE je.status = TRUE AND je.entry_date >= DATE '2026-10-01' AND je.entry_date < DATE '2026-11-01' LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "total_debe": "20183.51",
    "total_haber": "20183.51"
  }
]
```

**SQL generada**

```sql
SELECT COALESCE(SUM(jed.debit), 0) AS total_debe, COALESCE(SUM(jed.credit), 0) AS total_haber FROM public.journal_entry AS je JOIN public.journal_entry_detail AS jed ON jed.entry_id = je.id WHERE (je.entry_date >= CAST('2026-10-01' AS DATE) AND je.entry_date < CAST('2026-11-01' AS DATE)) AND je.status = TRUE LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "total_debe": "20183.51",
    "total_haber": "20183.51"
  }
]
```

</details>

<details><summary>TEST-345 — EX=True, VES=0.92</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=0.92053799999999997 -->

**Pregunta**

¿Cuál fue el saldo neto por cuenta contable en octubre de 2026?

**SQL gold**

```sql
SELECT aa.code, aa.name, SUM(jed.debit) - SUM(jed.credit) AS saldo FROM journal_entry je JOIN journal_entry_detail jed ON jed.entry_id = je.id JOIN accounting_account aa ON aa.id = jed.account_id WHERE je.status = TRUE AND je.entry_date >= DATE '2026-10-01' AND je.entry_date < DATE '2026-11-01' GROUP BY aa.id, aa.code, aa.name ORDER BY aa.code LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "code": "101",
    "name": "Caja",
    "saldo": "-1052.69"
  },
  {
    "code": "1011",
    "name": "CajaPrincipal",
    "saldo": "10.00"
  },
  {
    "code": "104",
    "name": "Bancos - Cuentas Corrientes",
    "saldo": "-360.10"
  },
  {
    "code": "121",
    "name": "Cuentas por Cobrar Comerciales - Terceros",
    "saldo": "0.00"
  },
  {
    "code": "141",
    "name": "Adelantos de Remuneraciones al Personal",
    "saldo": "200.00"
  },
  {
    "code": "167",
    "name": "Tributos por Acreditar - IGV",
    "saldo": "66.67"
  },
  {
    "code": "201",
    "name": "Mercaderías",
    "saldo": "232.09"
  },
  {
    "code": "211",
    "name": "Productos Terminados",
    "saldo": "-3.46"
  },
  {
    "code": "241",
    "name": "Materias Primas",
    "saldo": "345.54"
  },
  {
    "code": "401",
    "name": "Tributos por Pagar - IGV",
    "saldo": "-61.97"
  },
  {
    "code": "40111",
    "name": "IGV - Cuenta Fiscal",
    "saldo": "43.45"
  },
  {
    "code": "4017",
    "name": "Impuesto a la Renta de Quinta Categoría por Pagar",
    "saldo": "-423.00"
  },
  {
    "code": "4031",
    "name": "EsSalud por Pagar",
    "saldo": "-1160.10"
  },
  {
    "code": "4032",
    "name": "ONP por Pagar",
    "saldo": "-394.36"
  },
  {
    "code": "407",
    "name": "Administradoras de Fondos de Pensiones (AFP) por Pagar",
    "saldo": "-1193.63"
  },
  {
    "code": "411",
    "name": "Remuneraciones por Pagar",
    "saldo": "-11019.97"
  },
  {
    "code": "421",
    "name": "Cuentas por Pagar Comerciales - Terceros",
    "saldo": "287.00"
  },
  {
    "code": "461",
    "name": "Cuentas por Pagar Diversas - Terceros",
    "saldo": "-219.00"
  },
  {
    "code": "611",
    "name": "Mercaderías - Variación de inventarios",
    "saldo": "-611.87"
  },
  {
    "code": "6211",
    "name": "Sueldos y Salarios",
    "saldo": "13230.96"
  },
  {
    "code": "6271",
    "name": "Régimen de Prestaciones de Salud (EsSalud)",
    "saldo": "1160.10"
  },
  {
    "code": "6274",
    "name": "Seguro de Vida Ley y otros Seguros del Personal",
    "saldo": "219.00"
  },
  {
    "code": "659",
    "name": "Otros Gastos de Gestión",
    "saldo": "300.00"
  },
  {
    "code": "691",
    "name": "Costo de Ventas de Mercaderías",
    "saldo": "749.57"
  },
  {
    "code": "701",
    "name": "Ventas de Mercaderías",
    "saldo": "-344.23"
  }
]
```

**SQL generada**

```sql
SELECT aa.code AS cuenta_codigo, aa.name AS cuenta_nombre, COALESCE(SUM(jed.debit), 0) - COALESCE(SUM(jed.credit), 0) AS saldo_neto FROM public.journal_entry AS je JOIN public.journal_entry_detail AS jed ON jed.entry_id = je.id JOIN public.accounting_account AS aa ON jed.account_id = aa.id WHERE (je.entry_date >= CAST('2026-10-01' AS DATE) AND je.entry_date < CAST('2026-11-01' AS DATE)) AND je.status = TRUE GROUP BY aa.code, aa.name ORDER BY cuenta_codigo LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "cuenta_codigo": "101",
    "cuenta_nombre": "Caja",
    "saldo_neto": "-1052.69"
  },
  {
    "cuenta_codigo": "1011",
    "cuenta_nombre": "CajaPrincipal",
    "saldo_neto": "10.00"
  },
  {
    "cuenta_codigo": "104",
    "cuenta_nombre": "Bancos - Cuentas Corrientes",
    "saldo_neto": "-360.10"
  },
  {
    "cuenta_codigo": "121",
    "cuenta_nombre": "Cuentas por Cobrar Comerciales - Terceros",
    "saldo_neto": "0.00"
  },
  {
    "cuenta_codigo": "141",
    "cuenta_nombre": "Adelantos de Remuneraciones al Personal",
    "saldo_neto": "200.00"
  },
  {
    "cuenta_codigo": "167",
    "cuenta_nombre": "Tributos por Acreditar - IGV",
    "saldo_neto": "66.67"
  },
  {
    "cuenta_codigo": "201",
    "cuenta_nombre": "Mercaderías",
    "saldo_neto": "232.09"
  },
  {
    "cuenta_codigo": "211",
    "cuenta_nombre": "Productos Terminados",
    "saldo_neto": "-3.46"
  },
  {
    "cuenta_codigo": "241",
    "cuenta_nombre": "Materias Primas",
    "saldo_neto": "345.54"
  },
  {
    "cuenta_codigo": "401",
    "cuenta_nombre": "Tributos por Pagar - IGV",
    "saldo_neto": "-61.97"
  },
  {
    "cuenta_codigo": "40111",
    "cuenta_nombre": "IGV - Cuenta Fiscal",
    "saldo_neto": "43.45"
  },
  {
    "cuenta_codigo": "4017",
    "cuenta_nombre": "Impuesto a la Renta de Quinta Categoría por Pagar",
    "saldo_neto": "-423.00"
  },
  {
    "cuenta_codigo": "4031",
    "cuenta_nombre": "EsSalud por Pagar",
    "saldo_neto": "-1160.10"
  },
  {
    "cuenta_codigo": "4032",
    "cuenta_nombre": "ONP por Pagar",
    "saldo_neto": "-394.36"
  },
  {
    "cuenta_codigo": "407",
    "cuenta_nombre": "Administradoras de Fondos de Pensiones (AFP) por Pagar",
    "saldo_neto": "-1193.63"
  },
  {
    "cuenta_codigo": "411",
    "cuenta_nombre": "Remuneraciones por Pagar",
    "saldo_neto": "-11019.97"
  },
  {
    "cuenta_codigo": "421",
    "cuenta_nombre": "Cuentas por Pagar Comerciales - Terceros",
    "saldo_neto": "287.00"
  },
  {
    "cuenta_codigo": "461",
    "cuenta_nombre": "Cuentas por Pagar Diversas - Terceros",
    "saldo_neto": "-219.00"
  },
  {
    "cuenta_codigo": "611",
    "cuenta_nombre": "Mercaderías - Variación de inventarios",
    "saldo_neto": "-611.87"
  },
  {
    "cuenta_codigo": "6211",
    "cuenta_nombre": "Sueldos y Salarios",
    "saldo_neto": "13230.96"
  },
  {
    "cuenta_codigo": "6271",
    "cuenta_nombre": "Régimen de Prestaciones de Salud (EsSalud)",
    "saldo_neto": "1160.10"
  },
  {
    "cuenta_codigo": "6274",
    "cuenta_nombre": "Seguro de Vida Ley y otros Seguros del Personal",
    "saldo_neto": "219.00"
  },
  {
    "cuenta_codigo": "659",
    "cuenta_nombre": "Otros Gastos de Gestión",
    "saldo_neto": "300.00"
  },
  {
    "cuenta_codigo": "691",
    "cuenta_nombre": "Costo de Ventas de Mercaderías",
    "saldo_neto": "749.57"
  },
  {
    "cuenta_codigo": "701",
    "cuenta_nombre": "Ventas de Mercaderías",
    "saldo_neto": "-344.23"
  }
]
```

</details>

<details><summary>TEST-346 — EX=True, VES=1.00</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=1 -->

**Pregunta**

¿Cuántos asientos registrados hubo por diario en octubre de 2026?

**SQL gold**

```sql
SELECT je.book, COUNT(*) AS total FROM journal_entry je WHERE je.status = TRUE AND je.entry_date >= DATE '2026-10-01' AND je.entry_date < DATE '2026-11-01' GROUP BY je.book ORDER BY total DESC LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "book": "Caja y bancos",
    "total": 32
  },
  {
    "book": "Ventas",
    "total": 27
  },
  {
    "book": "Compras",
    "total": 19
  },
  {
    "book": "Planillas",
    "total": 1
  },
  {
    "book": "Operaciones varias",
    "total": 1
  }
]
```

**SQL generada**

```sql
SELECT je.book AS diario, COUNT(*) AS total_asientos FROM public.journal_entry AS je WHERE (je.entry_date >= CAST('2026-10-01' AS DATE) AND je.entry_date < CAST('2026-11-01' AS DATE)) AND je.status = TRUE GROUP BY je.book LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "diario": "Ventas",
    "total_asientos": "27"
  },
  {
    "diario": "Planillas",
    "total_asientos": "1"
  },
  {
    "diario": "Compras",
    "total_asientos": "19"
  },
  {
    "diario": "Operaciones varias",
    "total_asientos": "1"
  },
  {
    "diario": "Caja y bancos",
    "total_asientos": "32"
  }
]
```

</details>

<details><summary>TEST-347 — EX=True, VES=1.00</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=1 -->

**Pregunta**

¿Qué asientos registrados no cuadraron entre debe y haber en octubre de 2026? Indica el código, la fecha, el total al debe y el total al haber de cada asiento.

**SQL gold**

```sql
SELECT je.code, je.entry_date, SUM(jed.debit) AS total_debe, SUM(jed.credit) AS total_haber FROM journal_entry je JOIN journal_entry_detail jed ON jed.entry_id = je.id WHERE je.status = TRUE AND je.entry_date >= DATE '2026-10-01' AND je.entry_date < DATE '2026-11-01' GROUP BY je.id, je.code, je.entry_date HAVING ABS(SUM(jed.debit) - SUM(jed.credit)) > 0.01 ORDER BY je.entry_date DESC LIMIT 50
```

**Respuesta SQL gold**

```json
[]
```

**SQL generada**

```sql
SELECT je.code AS codigo, je.entry_date AS fecha, COALESCE(SUM(jed.debit), 0) AS total_debe, COALESCE(SUM(jed.credit), 0) AS total_haber FROM public.journal_entry AS je JOIN public.journal_entry_detail AS jed ON jed.entry_id = je.id WHERE (je.entry_date >= CAST('2026-10-01' AS DATE) AND je.entry_date < CAST('2026-11-01' AS DATE)) AND je.status = TRUE GROUP BY je.id, je.code, je.entry_date HAVING ABS(COALESCE(SUM(jed.debit), 0) - COALESCE(SUM(jed.credit), 0)) > 0.01 LIMIT 50
```

**Respuesta SQL generada**

```json
[]
```

</details>

<details><summary>TEST-348 — EX=True, VES=1.00</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=1 -->

**Pregunta**

¿Cuál fue el saldo neto del elemento contable 3 en octubre de 2026?

**SQL gold**

```sql
SELECT COALESCE(SUM(jed.debit), 0) - COALESCE(SUM(jed.credit), 0) AS saldo FROM journal_entry je JOIN journal_entry_detail jed ON jed.entry_id = je.id JOIN accounting_account aa ON aa.id = jed.account_id WHERE je.status = TRUE AND aa.code LIKE '3%' AND je.entry_date >= DATE '2026-10-01' AND je.entry_date < DATE '2026-11-01' LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "saldo": "0"
  }
]
```

**SQL generada**

```sql
SELECT COALESCE(SUM(jed.debit), 0) - COALESCE(SUM(jed.credit), 0) AS saldo_neto FROM public.journal_entry_detail AS jed JOIN public.journal_entry AS je ON jed.entry_id = je.id JOIN public.accounting_account AS aa ON jed.account_id = aa.id WHERE (aa.code LIKE '3%' AND je.entry_date >= CAST('2026-10-01' AS DATE) AND je.entry_date < CAST('2026-11-01' AS DATE)) AND je.status = TRUE LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "saldo_neto": "0"
  }
]
```

</details>

<details><summary>TEST-349 — EX=True, VES=0.97</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=0.96816899999999995 -->

**Pregunta**

¿Cuánto sumaron el debe y el haber por tipo de cuenta en octubre de 2026?

**SQL gold**

```sql
SELECT aa.type, SUM(jed.debit) AS total_debe, SUM(jed.credit) AS total_haber FROM journal_entry je JOIN journal_entry_detail jed ON jed.entry_id = je.id JOIN accounting_account aa ON aa.id = jed.account_id WHERE je.status = TRUE AND je.entry_date >= DATE '2026-10-01' AND je.entry_date < DATE '2026-11-01' GROUP BY aa.type ORDER BY aa.type LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "type": "Activo",
    "total_debe": "3471.44",
    "total_haber": "4033.39"
  },
  {
    "type": "Costo",
    "total_debe": "749.57",
    "total_haber": "0.00"
  },
  {
    "type": "Gasto",
    "total_debe": "14910.06",
    "total_haber": "611.87"
  },
  {
    "type": "Ingreso",
    "total_debe": "0.00",
    "total_haber": "344.23"
  },
  {
    "type": "Pasivo",
    "total_debe": "1052.44",
    "total_haber": "15194.02"
  }
]
```

**SQL generada**

```sql
SELECT aa.type AS tipo_cuenta, COALESCE(SUM(jed.debit), 0) AS total_debe, COALESCE(SUM(jed.credit), 0) AS total_haber FROM public.journal_entry_detail AS jed JOIN public.journal_entry AS je ON jed.entry_id = je.id JOIN public.accounting_account AS aa ON jed.account_id = aa.id WHERE (je.entry_date >= CAST('2026-10-01' AS DATE) AND je.entry_date < CAST('2026-11-01' AS DATE)) AND je.status = TRUE GROUP BY aa.type LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "tipo_cuenta": "Ingreso",
    "total_debe": "0.00",
    "total_haber": "344.23"
  },
  {
    "tipo_cuenta": "Activo",
    "total_debe": "3471.44",
    "total_haber": "4033.39"
  },
  {
    "tipo_cuenta": "Costo",
    "total_debe": "749.57",
    "total_haber": "0.00"
  },
  {
    "tipo_cuenta": "Pasivo",
    "total_debe": "1052.44",
    "total_haber": "15194.02"
  },
  {
    "tipo_cuenta": "Gasto",
    "total_debe": "14910.06",
    "total_haber": "611.87"
  }
]
```

</details>

<details><summary>TEST-350 — EX=True, VES=0.99</summary>

<!-- sql-agent-case exact=false succeeded=true accuracy=true ves=0.98994700000000002 -->

**Pregunta**

¿Cuántos periodos contables con estado abierto estuvieron vigentes en algún momento de octubre de 2026?

**SQL gold**

```sql
SELECT COUNT(*) AS total FROM accounting_period ap WHERE ap.status = 'OPEN' AND ap.start_date < DATE '2026-11-01' AND ap.end_date >= DATE '2026-10-01' LIMIT 50
```

**Respuesta SQL gold**

```json
[
  {
    "total": 2
  }
]
```

**SQL generada**

```sql
SELECT COUNT(*) AS periodos_abiertos FROM public.accounting_period AS ap WHERE ap.status = 'OPEN' AND ap.start_date < CAST('2026-11-01' AS DATE) AND ap.end_date >= CAST('2026-10-01' AS DATE) LIMIT 50
```

**Respuesta SQL generada**

```json
[
  {
    "periodos_abiertos": "2"
  }
]
```

</details>
