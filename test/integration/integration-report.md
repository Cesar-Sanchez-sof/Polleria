# Reporte integration

Fecha: 2026-12-02T12:50:28.557000-05:00
Resultados: {'passed': 23}; total: 23
Persistencia simulada en integración HTTP/dominio; no acredita rollback real de PostgreSQL. Algunas pruebas heredadas usan servicios externos.

## integration/full-flow.test.ts

- [passed] E2E Test Suite: Flujo Completo de Salón, Unión de Mesas, Cobro Mozo y Asientos Contables Escenario 1: Control de Disponibilidad Inicial de Mesas debe calcular el aforo y disponibilidad correctamente con todas las mesas libres (2.2001999999999953 ms)
- [passed] E2E Test Suite: Flujo Completo de Salón, Unión de Mesas, Cobro Mozo y Asientos Contables Escenario 2: Unión de Mesas (Mesa 2 anexa a Mesa 3 con 0 Disponibilidad) al juntar Mesa 2 con Mesa 3, ambas mesas pasan a ocupadas con 0 disponibilidad (0.9763999999999555 ms)
- [passed] E2E Test Suite: Flujo Completo de Salón, Unión de Mesas, Cobro Mozo y Asientos Contables Escenario 3: Cobro Mozo con Yape y Emisión de Boleta (Mesa Única en Comprobante) debe emitir la Boleta consignando solo una mesa principal y generar asiento en Cuenta 102 (Billetera Digital) (32.47109999999998 ms)
- [passed] E2E Test Suite: Flujo Completo de Salón, Unión de Mesas, Cobro Mozo y Asientos Contables Escenario 4: Cobro Mozo con Tarjeta / POS y Emisión de Factura debe validar RUC, emitir Factura con mesa única y generar asiento en Cuenta 104 (Bancos) (2.0482000000000085 ms)
- [passed] E2E Test Suite: Flujo Completo de Salón, Unión de Mesas, Cobro Mozo y Asientos Contables Escenario 5: Cobro Mozo en Efectivo con Vuelto debe calcular el vuelto correcto y generar asiento en Cuenta 101 (Caja) (0.7993999999999915 ms)
- [passed] E2E Test Suite: Flujo Completo de Salón, Unión de Mesas, Cobro Mozo y Asientos Contables Escenario 6: Transformación de insumos (pollo + papas → 1/4 de pollo) en el diario general debe clasificar la cuenta de inventario: materia prima 241, producto transformado 211 y mercadería 201 (0.3687999999999647 ms)
- [passed] E2E Test Suite: Flujo Completo de Salón, Unión de Mesas, Cobro Mozo y Asientos Contables Escenario 6: Transformación de insumos (pollo + papas → 1/4 de pollo) en el diario general debe registrar un solo asiento en 'Operaciones varias': Debe 211 / Haber 241 por el valor consumido (4.549599999999998 ms)
- [passed] E2E Test Suite: Flujo Completo de Salón, Unión de Mesas, Cobro Mozo y Asientos Contables Escenario 6: Transformación de insumos (pollo + papas → 1/4 de pollo) en el diario general debe repartir el Haber entre 241 y 201 cuando un insumo es mercadería, manteniendo el asiento cuadrado (1.7871999999999844 ms)
- [passed] E2E Test Suite: Flujo Completo de Salón, Unión de Mesas, Cobro Mozo y Asientos Contables Escenario 6: Transformación de insumos (pollo + papas → 1/4 de pollo) en el diario general no debe asentar nada cuando los insumos no tienen costo (1.1579999999999586 ms)
- [passed] E2E Test Suite: Flujo Completo de Salón, Unión de Mesas, Cobro Mozo y Asientos Contables Escenario 6: Transformación de insumos (pollo + papas → 1/4 de pollo) en el diario general al anular el lote debe generar el asiento inverso: Debe 241 / Haber 211 (2.4886000000000195 ms)
- [passed] E2E Test Suite: Flujo Completo de Salón, Unión de Mesas, Cobro Mozo y Asientos Contables Escenario 6: Transformación de insumos (pollo + papas → 1/4 de pollo) en el diario general al anular un lote anterior a los asientos (sin asiento original) no debe crear nada (0.7328999999999724 ms)
## integration/products-http-domain.test.ts

- [passed] Productos: contrato HTTP integrado con servicio de dominio rechaza precio inválido 0 sin iniciar escritura (13.731200000000058 ms)
- [passed] Productos: contrato HTTP integrado con servicio de dominio rechaza precio inválido -1 sin iniciar escritura (2.049099999999953 ms)
- [passed] Productos: contrato HTTP integrado con servicio de dominio rechaza precio inválido null sin iniciar escritura (1.9774999999999636 ms)
- [passed] Productos: contrato HTTP integrado con servicio de dominio rechaza precio inválido abc sin iniciar escritura (1.6376999999999953 ms)
- [passed] Productos: contrato HTTP integrado con servicio de dominio rechaza nombre vacío aunque haya precio (1.5374000000000478 ms)
- [passed] Productos: contrato HTTP integrado con servicio de dominio crea producto con receta y devuelve identificador persistido (5.164099999999962 ms)
- [passed] Productos: contrato HTTP integrado con servicio de dominio permite registrar un insumo no vendible sin precio (1.8894999999999982 ms)
- [passed] Productos: contrato HTTP integrado con servicio de dominio convierte duplicado de persistencia en conflicto HTTP (1.5857999999999493 ms)
- [passed] Productos: contrato HTTP integrado con servicio de dominio combina búsqueda y filtro de carta excluyendo inactivos (2.6503999999999905 ms)
- [passed] Productos: contrato HTTP integrado con servicio de dominio incluye inactivos solo con solicitud explícita (2.586500000000001 ms)
- [passed] Productos: contrato HTTP integrado con servicio de dominio stock 0 determina disponibilidad false en la respuesta (1.7087999999999965 ms)
- [passed] Productos: contrato HTTP integrado con servicio de dominio stock 2 determina disponibilidad true en la respuesta (4.303899999999999 ms)