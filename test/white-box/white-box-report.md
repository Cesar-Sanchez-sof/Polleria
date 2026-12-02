# Pruebas de caja blanca

- **Fecha de ejecución:** 2026-12-02 12:04:54 (America/Lima)
- **Zona horaria:** America/Lima
- **Comando:** ``npx vitest run test/white-box``
- **Resultado:** 51/51 pruebas aprobadas; 0 fallidas; 0 omitidas.
- **Duración agregada:** 5479 ms (suma de tiempos por archivo)
- **PDF:** ``white-box-latest.pdf``

## Resultado por archivo

| Archivo | Estado | Pruebas | Duración (ms) |
|---|---:|---:|---:|
| test/white-box/architecture/architecture-doc.test.ts | passed | 7 | 10 |
| test/white-box/architecture/db-diagram-hr.test.ts | passed | 16 | 7 |
| test/white-box/architecture/layer-enforcement.test.ts | passed | 5 | 55 |
| test/white-box/architecture/manuals-doc.test.ts | passed | 7 | 11 |
| test/white-box/concurrency/auth-cache.test.ts | passed | 3 | 69 |
| test/white-box/concurrency/external-resources-concurrency.test.ts | passed | 4 | 3297 |
| test/white-box/concurrency/http-apis-concurrency.test.ts | passed | 5 | 83 |
| test/white-box/concurrency/typescript-async-concurrency.test.ts | passed | 4 | 1948 |

## Casos individuales

### test/white-box/architecture/architecture-doc.test.ts
- ✅ Documentación Integral de Arquitectura (Todos los Módulos) define las 6 capas arquitectónicas del sistema (2.4742 ms)
- ✅ Documentación Integral de Arquitectura (Todos los Módulos) cubre todos los módulos funcionales del ERP: Compras, Ventas, Inventario, Contabilidad, RRHH, Seguridad (0.749700000000018 ms)
- ✅ Documentación Integral de Arquitectura (Todos los Módulos) incluye los 8 Bounded Contexts de servicios de dominio DDD (1.04559999999998 ms)
- ✅ Documentación Integral de Arquitectura (Todos los Módulos) todas las conexiones (edges) apuntan a nodos válidos y existentes (2.07839999999999 ms)
- ✅ Documentación Integral de Arquitectura (Todos los Módulos) define los 7 ciclos de vida operativos (Ventas, Compras, Inventario, Contabilidad, RRHH, Seguridad, IA) (2.93529999999998 ms)
- ✅ Documentación Integral de Arquitectura (Todos los Módulos) define las 6 cajas contenedoras (subgraphs) de la arquitectura (0.42349999999999 ms)
- ✅ Documentación Integral de Arquitectura (Todos los Módulos) la ruta /docs/architecture está registrada con permisos de acceso (0.219400000000007 ms)

### test/white-box/architecture/db-diagram-hr.test.ts
- ✅ diagrama de BD: tablas de Recursos Humanos Employee tiene los mismos campos que el schema de Prisma (2.15379999999999 ms)
- ✅ diagrama de BD: tablas de Recursos Humanos Shift tiene los mismos campos que el schema de Prisma (0.284899999999993 ms)
- ✅ diagrama de BD: tablas de Recursos Humanos EmployeeShift tiene los mismos campos que el schema de Prisma (0.244100000000003 ms)
- ✅ diagrama de BD: tablas de Recursos Humanos ShiftTemplate tiene los mismos campos que el schema de Prisma (0.250099999999975 ms)
- ✅ diagrama de BD: tablas de Recursos Humanos EmploymentContract tiene los mismos campos que el schema de Prisma (0.289400000000001 ms)
- ✅ diagrama de BD: tablas de Recursos Humanos ContractScheduleDay tiene los mismos campos que el schema de Prisma (0.212399999999946 ms)
- ✅ diagrama de BD: tablas de Recursos Humanos Attendance tiene los mismos campos que el schema de Prisma (0.234499999999969 ms)
- ✅ diagrama de BD: tablas de Recursos Humanos AttendanceMark tiene los mismos campos que el schema de Prisma (0.22829999999999 ms)
- ✅ diagrama de BD: tablas de Recursos Humanos LeaveRequest tiene los mismos campos que el schema de Prisma (0.470699999999965 ms)
- ✅ diagrama de BD: tablas de Recursos Humanos EmployeeInsurance tiene los mismos campos que el schema de Prisma (0.358000000000004 ms)
- ✅ diagrama de BD: tablas de Recursos Humanos SalaryAdvance tiene los mismos campos que el schema de Prisma (0.237700000000018 ms)
- ✅ diagrama de BD: tablas de Recursos Humanos PayrollPeriod tiene los mismos campos que el schema de Prisma (0.218499999999949 ms)
- ✅ diagrama de BD: tablas de Recursos Humanos Payroll tiene los mismos campos que el schema de Prisma (0.226900000000001 ms)
- ✅ diagrama de BD: tablas de Recursos Humanos cada llave foránea de RR. HH. tiene su relación dibujada (0.643399999999986 ms)
- ✅ diagrama de BD: tablas de Recursos Humanos los asientos de planilla (JournalEntry.payrollPeriodId) y adelantos están conectados (0.189700000000016 ms)
- ✅ diagrama de BD: tablas de Recursos Humanos ninguna entidad aparece dos veces en el diseño de columnas (0.2346 ms)

### test/white-box/architecture/layer-enforcement.test.ts
- ✅ Arquitectura por Dominio - Cierre y Reforzamiento (6/6) eslint.config.mjs debe tener la regla 'no-restricted-imports' configurada en nivel 'error' (1.89889999999997 ms)
- ✅ Arquitectura por Dominio - Cierre y Reforzamiento (6/6) AGENTS.md debe documentar las reglas de capas e impedir importaciones de Prisma en app/ (0.492999999999995 ms)
- ✅ Arquitectura por Dominio - Cierre y Reforzamiento (6/6) README.md debe documentar la arquitectura por dominio y la regla de capas en nivel error (0.392600000000016 ms)
- ✅ Arquitectura por Dominio - Cierre y Reforzamiento (6/6) Erradicación total del monolito legacy: Cero importaciones directas de @/lib/prisma en todo el directorio app/ (49.605 ms)
- ✅ Arquitectura por Dominio - Cierre y Reforzamiento (6/6) Organización modular de lib/services: debe estructurarse en subdirectorios temáticos por dominio (DDD) (1.72989999999999 ms)

### test/white-box/architecture/manuals-doc.test.ts
- ✅ Manual de Usuario y Manual de Despliegue (/docs) registra permisos y rutas RBAC válidas para ambos manuales (3.8451 ms)
- ✅ Manual de Usuario y Manual de Despliegue (/docs) incluye ambos enlaces dentro de la sección DOCUMENTACIÓN del Sidebar (0.584100000000035 ms)
- ✅ Manual de Usuario y Manual de Despliegue (/docs) todos los códigos de permiso usados en el Manual de Usuario existen en VALID_CODES (2.87780000000004 ms)
- ✅ Manual de Usuario y Manual de Despliegue (/docs) incluye al menos una sección general accesible sin permisos de módulo y filtra según permisos del rol (0.942800000000034 ms)
- ✅ Manual de Usuario y Manual de Despliegue (/docs) otorga manual.ver a todos los roles base en seed-roles.ts (0.413200000000018 ms)
- ✅ Manual de Usuario y Manual de Despliegue (/docs) el Manual de Despliegue contiene secciones, variables de entorno obligatorias y troubleshooting (0.854399999999998 ms)
- ✅ Manual de Usuario y Manual de Despliegue (/docs) restringe Imprimir/PDF solo al Administrador (superuser) y configura reglas A4 sin romper tickets 80mm (0.846599999999967 ms)

### test/white-box/concurrency/auth-cache.test.ts
- ✅ Auth Cache y Singleflight para alta concurrencia HTTP deduplica 50 llamadas concurrentes para el mismo userId (singleflight) y luego responde desde caché (25.2939 ms)
- ✅ Auth Cache y Singleflight para alta concurrencia HTTP invalida de inmediato por userId o globalmente cuando cambia un usuario o rol (0.999599999999987 ms)
- ✅ Auth Cache y Singleflight para alta concurrencia HTTP vuelve a consultar al expirar el TTL corto (42.6384 ms)

### test/white-box/concurrency/external-resources-concurrency.test.ts
- ✅ Evaluación CA-03: Concurrencia de Accesos a Base de Datos y Recursos Externos 1. Neon PostgreSQL / Prisma Connection Pool bajo contención simula agotamiento de pool (P2024) con 20 transacciones paralelas sobre límite de 5 conexiones y recupera al liberar (25.5042 ms)
- ✅ Evaluación CA-03: Concurrencia de Accesos a Base de Datos y Recursos Externos 2. AWS S3 / Neon Object Storage: carga concurrente en lotes procesa 50 comprobantes concurrentes con maxConcurrency=20 sin colisión de rutas S3 (3243.8216 ms)
- ✅ Evaluación CA-03: Concurrencia de Accesos a Base de Datos y Recursos Externos 3. RENIEC / SUNAT (json.pe) bajo ráfaga concurrente con degradación 429/503 resuelve 40 consultas paralelas de DNI/RUC sin rechazos no manejados ni mezcla de respuestas (23.8552 ms)
- ✅ Evaluación CA-03: Concurrencia de Accesos a Base de Datos y Recursos Externos 4. Upstash Redis: locks distribuidos (SET NX) y contadores atómicos bajo 100 ops paralelas garantiza exclusión mutua y conteo atómico exacto usando @upstash/redis sobre transporte HTTP paralelo (3.7179000000001 ms)

### test/white-box/concurrency/http-apis-concurrency.test.ts
- ✅ Evaluación CA-01: Concurrencia de Peticiones HTTP a Todas las APIs 1. Cobertura integral del inventario de rutas app/api/** el catálogo de pruebas de carga cubre el 100% de los Route Handlers existentes en app/api/ (20.3598999999999 ms)
- ✅ Evaluación CA-01: Concurrencia de Peticiones HTTP a Todas las APIs 1. Cobertura integral del inventario de rutas app/api/** todos los endpoints seguros de lectura resuelven URLs concretas con query params válidos (4.03019999999992 ms)
- ✅ Evaluación CA-01: Concurrencia de Peticiones HTTP a Todas las APIs 2. Aislamiento de contexto y manejo de errores bajo ráfagas HTTP concurrentes soporta 90 invocaciones HTTP paralelas multi-usuario en createApiHandler sin mezcla de sesiones ni payloads (33.1586 ms)
- ✅ Evaluación CA-01: Concurrencia de Peticiones HTTP a Todas las APIs 2. Aislamiento de contexto y manejo de errores bajo ráfagas HTTP concurrentes mapea determinísticamente errores concurrentes (400, 403, 404, 409, 200) sin fugas de estado (10.4002 ms)
- ✅ Evaluación CA-01: Concurrencia de Peticiones HTTP a Todas las APIs 3. Concurrencia de conexiones SSE y broadcasts en /api/realtime soporta 200 clientes SSE concurrentes recibiendo 50 broadcasts paralelos y limpia al desconectar (14.8561 ms)

### test/white-box/concurrency/typescript-async-concurrency.test.ts
- ✅ Evaluación CA-02: Concurrencia de Operaciones Asíncronas en TypeScript mide Event Loop Lag y aislamiento bajo verificaciones bcrypt paralelas (simulación de ráfaga de login) (1264.0387 ms)
- ✅ Evaluación CA-02: Concurrencia de Operaciones Asíncronas en TypeScript construye y firma 30 comprobantes XML UBL 2.1 + XMLDSIG en paralelo con Promise.all sin colisiones (159.6336 ms)
- ✅ Evaluación CA-02: Concurrencia de Operaciones Asíncronas en TypeScript aplica backpressure acotando promesas concurrentes (maxConcurrency=5) sobre 45 tareas con fallos parciales (140.9175 ms)
- ✅ Evaluación CA-02: Concurrencia de Operaciones Asíncronas en TypeScript evita Race Conditions en descuento simultáneo de stock y doble cobro mediante serialización por llave (382.7928 ms)

