/**
 * Catálogo de casos de uso de la API. Cada operación se identifica como "MÉTODO /ruta" (con
 * `{id}` para segmentos dinámicos). `/api/openapi` lo mezcla con el JSDoc `@openapi` de cada
 * route handler: añade "Casos de uso", el permiso RBAC y las respuestas de error comunes.
 *
 * Al crear un endpoint nuevo agrega aquí su entrada: `test/black-box/api/openapi-use-cases.test.ts`
 * falla si alguna operación de `app/api/**` queda sin casos de uso.
 */
export interface UseCaseEntry {
  /** Resumen; solo se usa si el handler no declara `summary` en su `@openapi`. */
  summary?: string;
  /** Tag; solo se usa si el handler no declara `tags`. */
  tag?: string;
  /** Situaciones reales de la pollería en que se invoca el endpoint. */
  uses: string[];
}

export const USE_CASES: Record<string, UseCaseEntry> = {
  // ---------------- Autenticación y autoservicio ----------------
  "POST /api/auth/login": {
    uses: [
      "El mozo o cajero inicia turno con su usuario y clave en la tablet del salón.",
      "Al iniciar sesión se marca su asistencia automáticamente si tiene turno.",
    ],
  },
  "POST /api/auth/logout": {
    uses: [
      "Al cerrar turno el trabajador cierra sesión y queda registrada su salida.",
      "Cerrar sesión en una caja compartida para que el siguiente cajero ingrese con su usuario.",
    ],
  },
  "GET /api/auth/me": {
    uses: [
      "El frontend consulta quién está logueado y qué permisos tiene para mostrar u ocultar menús.",
      "Detectar sesión vencida y redirigir al login.",
    ],
  },
  "GET /api/me": {
    uses: ["El trabajador abre «Mi perfil» y ve su contrato, vacaciones disponibles y adelantos."],
  },
  "GET /api/me/attendance": {
    uses: ["El cocinero revisa su asistencia del mes: tardanzas y horas extra."],
  },
  "POST /api/me/attendance": {
    uses: ["El trabajador marca su ingreso o salida desde su celular al llegar al local."],
  },
  "POST /api/me/leaves": {
    uses: ["Un mozo solicita 7 días de vacaciones o un permiso por cita médica."],
  },
  "PATCH /api/me/leaves": {
    uses: ["El trabajador anula una solicitud que aún está pendiente de aprobación."],
  },
  "POST /api/me/advances": {
    uses: ["Un trabajador pide un adelanto de sueldo en cuotas antes de fin de mes."],
  },
  "GET /api/me/payslips": {
    uses: ["El trabajador descarga o imprime sus boletas de pago de los últimos meses."],
  },

  // ---------------- Seguridad: usuarios, roles, auditoría ----------------
  "POST /api/agents/evaluations": {
    tag: "AgentEvaluations",
    uses: [
      "El administrador inicia una evaluación del agente SQL desde la consola y recibe un identificador para seguir el proceso.",
    ],
  },
  "GET /api/agents/evaluations": {
    tag: "AgentEvaluations",
    uses: [
      "La consola consulta el progreso y los resultados de una evaluación en curso usando su identificador.",
    ],
  },
  "DELETE /api/agents/evaluations": {
    tag: "AgentEvaluations",
    uses: ["El administrador cancela una evaluación del agente que ya no necesita continuar."],
  },
  "GET /api/users": {
    uses: [
      "El administrador revisa quién tiene acceso al sistema.",
      "Buscar usuarios activos por rol para reasignar funciones.",
    ],
  },
  "POST /api/users": { uses: ["Crear el usuario de un nuevo cajero con su rol de Caja."] },
  "PUT /api/users/{id}": { uses: ["Cambiar el rol de un mozo que pasa a administrador de turno."] },
  "PATCH /api/users/{id}": {
    uses: ["Desactivar el usuario de un trabajador que renunció sin borrar su historial."],
  },
  "GET /api/roles": {
    uses: ["Listar los roles (Administrador, Cajero, Mozo, Cocina) y sus permisos."],
  },
  "POST /api/roles": {
    uses: ["Crear el rol «Supervisor de salón» con permisos de pedidos y caja, sin contabilidad."],
  },
  "GET /api/roles/dashboards": {
    uses: [
      "Mostrar en el formulario de un rol la lista de tableros para marcar a cuáles puede entrar o cuáles puede editar.",
    ],
  },
  "GET /api/roles/{id}": { uses: ["Ver el detalle de permisos de un rol antes de editarlo."] },
  "PUT /api/roles/{id}": {
    uses: [
      "Quitar el permiso de anular ventas a un rol de mozos.",
      "Dar al rol «Supervisor» acceso de solo lectura al tablero de ventas diarias.",
    ],
  },
  "DELETE /api/roles/{id}": {
    uses: ["Eliminar un rol obsoleto que ya no tiene usuarios asignados."],
  },
  "GET /api/audit-logs": {
    uses: [
      "Investigar quién anuló una venta o modificó un precio y a qué hora.",
      "Exportar la bitácora para una revisión de control interno.",
    ],
  },

  // ---------------- Recursos humanos ----------------
  "GET /api/employees": {
    uses: [
      "Ver la plantilla activa por área (cocina, salón, caja).",
      "Buscar a un trabajador por DNI o nombre.",
    ],
  },
  "POST /api/employees": {
    uses: ["Registrar a un nuevo parrillero con su contrato, AFP/ONP y horario en un solo paso."],
  },
  "GET /api/employees/{id}": {
    uses: [
      "Abrir la ficha del trabajador: datos, contrato vigente, boletas y saldo de vacaciones.",
    ],
  },
  "PUT /api/employees/{id}": { uses: ["Actualizar teléfono, domicilio o contacto de emergencia."] },
  "POST /api/employees/{id}/access": {
    uses: ["Dar acceso al sistema a un empleado ya registrado (crear su usuario con rol)."],
  },
  "GET /api/contracts": {
    uses: [
      "Ver contratos próximos a vencer para renovarlos a tiempo.",
      "Listar contratos por área o tipo (plazo fijo, prácticas, tiempo parcial).",
    ],
  },
  "POST /api/contracts": {
    uses: [
      "Registrar el contrato de un trabajador existente, validando jornada de 48 h y descanso semanal.",
    ],
  },
  "GET /api/contracts/alerts": {
    uses: [
      "Mostrar en el tablero de RR. HH. contratos por vencer y trabajadores sin contrato vigente.",
    ],
  },
  "GET /api/contracts/{id}": {
    uses: ["Revisar horario pactado, sueldo y régimen de un contrato."],
  },
  "PUT /api/contracts/{id}": {
    uses: ["Registrar una adenda: subir el sueldo del cocinero o cambiar su horario."],
  },
  "POST /api/contracts/{id}": {
    uses: [
      "Renovar el contrato a plazo fijo de un mozo al vencer.",
      "Registrar el cese por renuncia o despido: desactiva su usuario y retira turnos futuros.",
    ],
  },
  "GET /api/contracts/{id}/settlement": {
    uses: [
      "Calcular la liquidación de beneficios sociales de quien renuncia (CTS, gratificación y vacaciones truncas).",
      "Simular cuánto costaría el cese de un trabajador con contrato vigente.",
    ],
  },
  "POST /api/contracts/{id}/settlement": {
    uses: [
      "Liquidar a un cocinero que renunció: registra el asiento de beneficios sociales y cancela su adelanto pendiente.",
      "Pagar la liquidación por transferencia o efectivo y dejar el asiento de pago en caja/bancos.",
    ],
  },
  "GET /api/shift-templates": {
    uses: [
      "Listar turnos base (mañana, tarde, noche) al armar horarios.",
      "Poblar el selector de turnos al crear un contrato.",
    ],
  },
  "POST /api/shift-templates": { uses: ["Crear el turno «Cierre de parrilla 18:00–02:00»."] },
  "PUT /api/shift-templates/{id}": { uses: ["Ajustar la hora de inicio de un turno base."] },
  "PATCH /api/shift-templates/{id}": { uses: ["Desactivar un turno que ya no se usa."] },
  "GET /api/schedules": { uses: ["Ver los turnos programados de la semana por día y área."] },
  "POST /api/schedules": {
    uses: ["Programar un turno de salón para el sábado con la dotación necesaria."],
  },
  "POST /api/schedules/generate": {
    uses: [
      "Generar automáticamente los turnos de la semana a partir del horario pactado en cada contrato.",
    ],
  },
  "GET /api/schedules/{id}": { uses: ["Ver quién está asignado a un turno y su cobertura."] },
  "PUT /api/schedules/{id}": { uses: ["Reprogramar un turno por feriado o evento."] },
  "DELETE /api/schedules/{id}": { uses: ["Cancelar un turno por día sin atención."] },
  "PUT /api/schedules/{id}/employees": {
    uses: ["Cambiar los trabajadores de un turno cuando alguien falta o se intercambia."],
  },
  "GET /api/attendance": {
    uses: [
      "Ver el parte diario: quién llegó, tardanzas y faltas.",
      "Revisar la asistencia mensual de un trabajador antes de calcular la planilla.",
    ],
  },
  "POST /api/attendance": {
    uses: ["El encargado marca manualmente la entrada de quien olvidó marcar."],
  },
  "PUT /api/attendance": {
    uses: ["Corregir una marca errónea o justificar una falta con su sustento."],
  },
  "GET /api/attendance/marks": {
    uses: ["Auditar las marcaciones (origen, IP, dispositivo) ante un reclamo de tardanza."],
  },
  "GET /api/leaves": {
    uses: [
      "Revisar solicitudes de vacaciones y permisos pendientes.",
      "Evitar cruces: ver quién estará de vacaciones en una fecha.",
    ],
  },
  "POST /api/leaves": { uses: ["RR. HH. registra un descanso médico con su N.° de CITT."] },
  "PATCH /api/leaves/{id}": {
    uses: [
      "Aprobar o rechazar vacaciones validando el saldo y el récord vacacional.",
      "Anular una licencia aprobada por error.",
    ],
  },
  "GET /api/insurances": {
    uses: ["Controlar vencimiento de Vida Ley, SCTR o EPS de la plantilla."],
  },
  "POST /api/insurances": {
    uses: ["Registrar la póliza de Vida Ley de un trabajador desde su primer día."],
  },
  "PUT /api/insurances/{id}": { uses: ["Renovar una póliza con nuevas fechas y costo mensual."] },
  "PATCH /api/insurances/{id}": { uses: ["Dar de baja una cobertura al cesar el trabajador."] },
  "GET /api/advances": {
    uses: [
      "Ver adelantos pendientes de aprobar y saldos por descontar.",
      "Consultar el tope disponible de adelanto (50 % del sueldo) con ?limit_of.",
    ],
  },
  "POST /api/advances": {
    uses: ["Registrar un adelanto de emergencia a un mozo, en hasta 3 cuotas."],
  },
  "PATCH /api/advances/{id}": {
    uses: [
      "Aprobar y entregar el adelanto desde caja (genera el asiento contable).",
      "Rechazar o anular una solicitud.",
    ],
  },
  "GET /api/payroll": {
    uses: [
      "Revisar la planilla del mes con boletas y asientos.",
      "Ver el historial de planillas cerradas.",
    ],
  },
  "POST /api/payroll": {
    uses: ["Calcular la planilla de fin de mes con asistencia, horas extra, ONP/AFP y adelantos."],
  },
  "GET /api/payroll/{id}": {
    uses: ["Abrir una planilla para revisar boletas antes de aprobarla."],
  },
  "PATCH /api/payroll/{id}": {
    uses: ["Aprobar la planilla (asiento de devengo), pagarla o reabrirla ante un error."],
  },
  "PUT /api/payroll/lines/{id}": {
    uses: ["Agregar un bono por buen desempeño o un descuento judicial a una boleta."],
  },
  "GET /api/payroll/social-benefits": {
    uses: [
      "Calcular cuánto provisionar para las gratificaciones de julio y diciembre.",
      "Conocer el monto a depositar de CTS cada 15 de mayo y 15 de noviembre.",
    ],
  },

  // ---------------- Ventas, pedidos, mesas, caja ----------------
  "GET /api/orders": {
    uses: [
      "La cocina ve los pedidos en curso por estado.",
      "El cajero lista pedidos por tipo (mesa, llevar, delivery).",
    ],
  },
  "POST /api/orders": {
    uses: ["El mozo toma el pedido de la mesa 5: 1 pollo a la brasa + gaseosa."],
  },
  "GET /api/orders/{id}": {
    uses: ["Ver el detalle de un pedido para cobrar o reimprimir la comanda."],
  },
  "PUT /api/orders/{id}": { uses: ["Agregar ítems cuando la mesa pide más o cambiar una cremas."] },
  "PATCH /api/orders/{id}": {
    uses: ["Cocina avanza una comanda de recibida a preparación, lista y servida."],
  },
  "DELETE /api/orders/{id}": {
    uses: ["Cancelar un pedido que el cliente no recogió (queda en auditoría)."],
  },
  "GET /api/orders/drinks": { uses: ["El bar ve las bebidas pendientes de entrega."] },
  "PATCH /api/orders/drinks": { uses: ["El bartender marca bebidas como entregadas."] },
  "GET /api/sales": {
    uses: ["Listar ventas del día para el cierre de caja.", "Buscar una venta por comprobante."],
  },
  "POST /api/sales": {
    uses: [
      "Cobrar un pedido: boleta o factura con uno o varios medios de pago (efectivo, Yape, tarjeta).",
    ],
  },
  "GET /api/sales/voucher/{id}": { uses: ["Reimprimir el comprobante o ticket de una venta."] },
  "GET /api/sales/voucher/{id}/yape-proof": {
    uses: ["Ver la captura del pago con Yape para verificar el nombre y la operación."],
  },
  "GET /api/tables": { uses: ["El mozo ve el mapa del salón con mesas libres y ocupadas."] },
  "POST /api/tables": { uses: ["Agregar mesas nuevas al área «Terraza»."] },
  "PUT /api/tables/{id}": { uses: ["Cambiar capacidad o área de una mesa."] },
  "DELETE /api/tables/{id}": { uses: ["Retirar una mesa del salón que ya no se usa."] },
  "GET /api/customers": { uses: ["Buscar un cliente frecuente por DNI/RUC al emitir factura."] },
  "POST /api/customers": { uses: ["Registrar a un cliente nuevo que pide factura a su empresa."] },
  "GET /api/payment-methods": {
    uses: ["Cargar los medios de pago (efectivo, Yape, Plin, tarjeta) en la pantalla de cobro."],
  },
  "GET /api/products": {
    uses: [
      "Mostrar la carta de platos y bebidas con precio al tomar pedidos.",
      "Consultar productos con stock bajo.",
    ],
  },
  "POST /api/products": {
    uses: ["Crear el plato «1/4 pollo con papas» con su receta de insumos."],
  },
  "GET /api/products/{id}": { uses: ["Ver el detalle de un plato y su receta."] },
  "PUT /api/products/{id}": {
    uses: ["Actualizar precio de la carta por alza del costo del pollo."],
  },
  "PATCH /api/products/{id}": { uses: ["Marcar un plato como agotado o ajustar su stock."] },
  "DELETE /api/products/{id}": { uses: ["Retirar un plato descontinuado de la carta."] },
  "GET /api/cash-sessions": {
    uses: ["El cajero ve su sesión de caja abierta y el historial de arqueos."],
  },
  "POST /api/cash-sessions": {
    uses: [
      "Abrir caja al iniciar el turno con el efectivo inicial (sencillo): abre la gaveta física e imprime el ticket de apertura.",
    ],
  },
  "GET /api/cash-sessions/drawer": {
    uses: [
      "Verificar si la caja física está conectada (modo real) o en simulación.",
      "En modo simulado, ver los tickets y aperturas de gaveta que se habrían impreso.",
    ],
  },
  "POST /api/cash-sessions/drawer": {
    uses: [
      "El cajero abre la gaveta sin venta para dar vuelto, indicando el motivo (queda en auditoría).",
    ],
  },
  "POST /api/cash-sessions/{id}/close": {
    uses: [
      "Cerrar caja al final del día: contar efectivo y registrar sobrante o faltante.",
      "Imprime el ticket de cierre y abre la gaveta para el arqueo físico.",
    ],
  },
  "GET /api/cash-sessions/movements": {
    uses: ["Revisar ingresos y egresos de caja chica del turno."],
  },
  "POST /api/cash-sessions/movements": {
    uses: ["Registrar el pago de un proveedor de hielo desde caja chica."],
  },
  "POST /api/payments/mercadopago/preference": {
    uses: ["Generar el link de pago con tarjeta para un pedido de delivery."],
  },
  "GET /api/payments/mercadopago/status": {
    uses: ["Confirmar si el cliente ya pagó antes de entregar el pedido."],
  },
  "POST /api/payments/mercadopago/yape": {
    uses: ["Cobrar con Yape mostrando el código de aprobación del cliente."],
  },
  "POST /api/webhooks/mercadopago": {
    uses: ["Mercado Pago notifica aprobaciones de pago para cerrar automáticamente la venta."],
  },
  "GET /api/webhooks/mercadopago": {
    uses: ["Verificar que el webhook está accesible al configurarlo en Mercado Pago."],
  },
  "GET /api/realtime": {
    uses: ["La pantalla de cocina recibe pedidos nuevos al instante sin recargar (SSE)."],
  },
  "POST /api/realtime": {
    uses: [
      "El servidor publica un evento (pedido listo, mesa liberada) a las pantallas conectadas.",
    ],
  },
  "GET /api/document-lookup": { uses: ["Autocompletar nombre al escribir un DNI en el cobro."] },
  "POST /api/document-lookup": { uses: ["Consultar RUC de un cliente que pide factura."] },

  // ---------------- Configuración ----------------
  "GET /api/settings/areas": { uses: ["Listar áreas del local (Salón, Terraza, Barra)."] },
  "POST /api/settings/areas": { uses: ["Crear el área «Salón VIP»."] },
  "PUT /api/settings/areas": { uses: ["Renombrar o reordenar un área."] },
  "DELETE /api/settings/areas": { uses: ["Eliminar un área sin mesas."] },
  "GET /api/settings/printers": {
    uses: ["Ver qué impresora imprime comandas de cocina y comprobantes."],
  },
  "PUT /api/settings/printers": {
    uses: ["Cambiar la impresora de cocina cuando se reemplaza el equipo."],
  },
  "GET /api/settings/restaurant": {
    uses: ["Cargar razón social, RUC, dirección e IGV para los comprobantes."],
  },
  "PUT /api/settings/restaurant": { uses: ["Actualizar datos fiscales del local."] },
  "GET /api/settings/restaurant/qr": {
    uses: ["Generar el QR de la carta digital para pegar en las mesas."],
  },
  "GET /api/settings/branding": { uses: ["Cargar logo y colores del local en la app."] },
  "PUT /api/settings/branding": { uses: ["Cambiar los colores de marca de la pollería."] },
  "POST /api/settings/branding/assets/{slot}": { uses: ["Subir el logo o favicon del local."] },
  "DELETE /api/settings/branding/assets/{slot}": {
    uses: ["Quitar el logo y volver al predeterminado."],
  },
  "GET /api/branding/assets/{slot}": {
    uses: ["Servir el logo público en login y comprobantes sin autenticación."],
  },
  "GET /api/settings/developer": {
    uses: ["Consultar el modo de integración (SUNAT beta/producción)."],
  },
  "PUT /api/settings/developer": {
    uses: ["Activar el modo de pruebas de integraciones externas."],
  },

  // ---------------- Contabilidad y reportes ----------------
  "GET /api/accounts": { uses: ["Mostrar el plan contable para elegir cuentas en un asiento."] },
  "POST /api/accounts": {
    uses: ["Crear la subcuenta «Gas para parrilla» bajo gastos operativos."],
  },
  "GET /api/accounts/{id}": { uses: ["Ver una cuenta y cuántas líneas de asiento la usan."] },
  "PATCH /api/accounts/{id}": { uses: ["Renombrar o desactivar una cuenta sin uso."] },
  "GET /api/accounting-periods": { uses: ["Ver qué meses están abiertos o cerrados."] },
  "POST /api/accounting-periods": { uses: ["Abrir el periodo contable del mes siguiente."] },
  "PATCH /api/accounting-periods": {
    uses: ["Cerrar el mes tras presentar el PDT y evitar asientos fuera de fecha."],
  },
  "GET /api/journal-entries": { uses: ["Consultar el libro de asientos por fecha o cuenta."] },
  "POST /api/journal-entries": { uses: ["Registrar a mano el pago del alquiler del local."] },
  "GET /api/journal-entries/{id}": {
    uses: ["Ver el detalle de un asiento y su origen (venta, compra, planilla)."],
  },
  "GET /api/journal-entries/accounts": {
    uses: ["Buscar cuentas imputables al digitar las líneas de un asiento."],
  },
  "GET /api/journal-entries/next-code": {
    uses: ["Obtener el siguiente correlativo del libro antes de crear un asiento."],
  },
  "GET /api/journal-entries/options": {
    uses: ["Cargar libros y tipos de asiento disponibles en el formulario."],
  },
  "GET /api/general-ledger": { uses: ["Ver el movimiento de la cuenta Caja y Bancos en el mes."] },
  "GET /api/trial-balance": {
    uses: ["Verificar que debe y haber cuadran antes de cerrar el mes."],
  },
  "GET /api/balance-sheet": { uses: ["Mostrar la situación financiera del local al cierre."] },
  "GET /api/income-statement": { uses: ["Ver ingresos, costo de ventas y utilidad del mes."] },
  "GET /api/cash-flow-statement": {
    uses: ["Entender de dónde viene y a dónde va el efectivo del mes."],
  },
  "GET /api/daily-book": { uses: ["Revisar el libro diario de un día para conciliar con caja."] },
  "GET /api/executive-summary": {
    uses: ["El dueño ve ventas, margen y gastos clave en una pantalla."],
  },
  "GET /api/accounting/dashboard": {
    uses: ["Cargar los indicadores contables del tablero principal."],
  },
  "POST /api/accounting/interpreter": {
    uses: [
      "Interpretar una pregunta contable en lenguaje natural y convertirla a filtros de reporte.",
    ],
  },
  "GET /api/dashboards/catalog": {
    uses: ["Listar los tableros y métricas disponibles según permisos."],
  },
  "POST /api/dashboards/query": {
    uses: ["Consultar los datos de un widget del tablero (ventas por hora, platos más vendidos)."],
  },
  "GET /api/dashboards/{id}/share": {
    uses: ["Listar los enlaces compartidos activos y permisos asignados a un tablero."],
  },
  "POST /api/dashboards/{id}/share": {
    uses: ["Generar o reutilizar el enlace público autenticado para compartir el tablero."],
  },
  "PATCH /api/dashboards/{id}/share": {
    uses: ["Modificar o revocar permisos específicos de usuarios o roles sobre el tablero."],
  },
  "DELETE /api/dashboards/{id}/share/{shareId}": {
    uses: ["Desactivar o revocar un enlace compartido de un tablero."],
  },
  "GET /api/dashboards/{id}/widgets/{widgetId}/data": {
    uses: ["Obtener los datos de un widget individual de forma segura desde el enlace compartido."],
  },
  "GET /api/ple/{book}": {
    uses: ["Descargar el libro electrónico PLE (diario, mayor, ventas, compras) para SUNAT."],
  },
  "POST /api/sire/purchases": {
    uses: ["Generar la propuesta de compras para conciliar con el SIRE."],
  },
  "POST /api/sire/test/{book}": {
    uses: ["Probar la generación de un libro SIRE sin enviarlo a SUNAT."],
  },
  "GET /api/purchases/without-voucher": {
    uses: ["Detectar compras sin comprobante para regularizarlas antes del cierre."],
  },

  // ---------------- Facturación electrónica y asistente ----------------
  "POST /api/sunat/boleta": {
    uses: ["Emitir la boleta electrónica UBL 2.1 de una venta hacia SUNAT beta."],
  },
  "GET /api/sunat/boleta": {
    uses: ["Consultar el estado de una boleta emitida y descargar su XML/CDR."],
  },
  "POST /api/sunat/liquidacion-compra": {
    uses: [
      "Emitir una liquidación de compra a un proveedor sin RUC (p. ej. un criador de pollos informal).",
    ],
  },
  "GET /api/sunat/liquidacion-compra": { uses: ["Consultar liquidaciones de compra emitidas."] },
  "POST /api/sunat/compras/validar-xml": {
    uses: ["Validar el XML de una factura de proveedor antes de registrar la compra."],
  },
  "GET /api/assistant": {
    uses: ["Recuperar el historial de la conversación con el asistente financiero."],
  },
  "POST /api/assistant": {
    uses: [
      "Preguntar «¿cuánto vendimos ayer en pollo a la brasa?» y recibir la respuesta con cifras.",
    ],
  },
  "POST /api/assistant/transcribe": {
    uses: ["El dueño dicta su pregunta por voz y se transcribe a texto."],
  },

  // ---------------- Almacenamiento (proxy de imágenes S3) ----------------
  "GET /api/storage/{...key}": {
    tag: "Settings",
    uses: [
      "El editor de tableros carga una imagen subida a S3 (logo del restaurante, imagen de widget) a través del proxy interno, evitando exponer las credenciales de Neon Object Storage al cliente.",
    ],
  },
};

/** Tags de operaciones sin `@openapi` propio. */
export const DEFAULT_TAG_BY_PREFIX: Array<[prefix: string, tag: string]> = [
  ["/api/accounting-periods", "AccountingPeriods"],
  ["/api/accounting", "Reports"],
  ["/api/accounts", "Accounts"],
  ["/api/assistant", "Assistant"],
  ["/api/balance-sheet", "Reports"],
  ["/api/branding", "Settings"],
  ["/api/cash-flow-statement", "Reports"],
  ["/api/daily-book", "Reports"],
  ["/api/dashboards", "Reports"],
  ["/api/executive-summary", "Reports"],
  ["/api/general-ledger", "Reports"],
  ["/api/journal-entries", "JournalEntries"],
  ["/api/purchases", "Reports"],
  ["/api/settings", "Settings"],
  ["/api/sire", "SIRE"],
  ["/api/sunat", "FacturacionElectronica"],
  ["/api/trial-balance", "Reports"],
];
