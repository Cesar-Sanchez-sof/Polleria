# Reporte de carga, estrés y concurrencia

Generado: 2026-12-02T12:50:57.962045-05:00

Reporte de mediciones previas. No se volvió a ejecutar carga. Escalones de 7 segundos: evidencia exploratoria, no certificación de capacidad sostenida.

- **Fecha de ejecución:** 2026-11-29T23:00:05.031Z
- **Objetivo (URL):** `http://localhost:3000`
- **Modo:** `safe`
- **Hardware local:** 16 núcleos CPU | 31.9 GB RAM | Node v24.16.0 (win32)

## 1. Veredicto de Capacidad (¿Cuántos usuarios simultáneos soporta?)

> **Capacidad máxima saludable (SLA p95 <= 3,000 ms y error < 5%):** **25 usuarios concurrentes activos (VUs)**
> **Punto de quiebre / degradación detectado:** **50 VUs** (p95=3338.1ms, error=0%)

## 2. Escalado HTTP de Todas las APIs (CA-01)

- **Rutas de lectura cubiertas en barrido inicial:** 63/63 respondieron OK (<400)
- **Muestras de archivo ausentes (404 esperado):** 1.
- **Endpoints más lentos en barrido:** `/api/attendance` (4373.1 ms), `/api/payroll/social-benefits` (4152.8 ms), `/api/ple/[book]` (3164.3 ms), `/api/sales` (2425.2 ms), `/api/me` (2254.2 ms)

| VUs | Requests | RPS | p50 (ms) | p95 (ms) | p99 (ms) | Max (ms) | Error % | SLA |
| :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **10** | 90 | 10.3 | 521.9 | 1980.6 | 2908.4 | 2908.4 | 0% | PASA |
| **25** | 209 | 23.5 | 680.7 | 2442.4 | 2669.7 | 2981.7 | 0% | PASA |
| **50** | 280 | 26.6 | 1127.9 | 3338.1 | 5340.4 | 5778.1 | 0% | QUIEBRE |
| **100** | 334 | 30.4 | 2076 | 4132 | 6281.9 | 7252.1 | 0% | QUIEBRE |

### CPU y RAM durante cada escalón (host del generador de carga)
CPU/RAM de este equipo y del proceso Node del generador; no son métricas internas del servidor remoto ni de Neon.

| VUs | CPU promedio / pico | RAM Node RSS promedio / pico | Heap Node pico | RAM libre mínima host |
| :---: | :---: | :---: | :---: | :---: |
| 10 | 13.4% / 28.1% | 82 / 83.7 MB | 21.2 MB | 9.13 GB |
| 25 | 31.3% / 54.6% | 90.1 / 97.4 MB | 23.9 MB | 8.78 GB |
| 50 | 29.1% / 52.3% | 96.1 / 105.9 MB | 24.6 MB | 8.46 GB |
| 100 | 36.2% / 63.9% | 98.8 / 104.5 MB | 23.6 MB | 8.66 GB |

- **Concurrencia SSE (`/api/realtime`):** 40/40 clientes simultáneos conectados, 5/5 broadcasts entregados (652.9 ms).

## 3. Concurrencia Asíncrona TypeScript / CPU (CA-02)

- **Ráfaga paralela de Login (`POST /api/auth/login` con `bcryptjs` 12 rounds):**
  - Logins simultáneos: **6**
  - Exitosos / Fallidos: **6 / 0**
  - Throughput CPU auth: **3.05 logins/seg** | p50: **1854.3 ms** | p95: **1966.1 ms**

## 4. Concurrencia a Base de Datos y Recursos Externos (CA-03)

### 4.1. Neon PostgreSQL (Prisma Pool)
| Concurrencia | OK | Error P2024 | Otros | Wall (ms) | p50 (ms) | p95 (ms) |
| :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| 5 | 5 | 0 | 0 | 1015.2 | 1006.3 | 1014.7 |
| 15 | 15 | 0 | 0 | 1069 | 994 | 1068.8 |
| 30 | 30 | 0 | 0 | 1038 | 123.3 | 998.3 |

### 4.2. Upstash Redis
| Concurrencia | OK | Errores | Wall (ms) | p50 (ms) | p95 (ms) |
| :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| 10 | 10 | 0 | 1491.6 | 1491.2 | 1491.5 |
| 30 | 30 | 0 | 415 | 414.9 | 414.9 |

### 4.3. AWS S3 / Neon Object Storage
- **Bucket:** `comprobantes`
- **15 HeadBucket paralelos:** 15/15 OK | p50: 369.2 ms | p95: 392.4 ms

### 4.4. RENIEC / SUNAT (`json.pe`)
- Omitido por defecto para proteger tu cuota de json.pe (ejecuta con --with-reniec para incluir 3 consultas paralelas).
