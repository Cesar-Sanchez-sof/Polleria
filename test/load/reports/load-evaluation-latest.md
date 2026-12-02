# Reporte de Segunda Evaluación: Carga, Estrés y Concurrencia

- **Fecha de ejecución:** 2026-12-02T18:09:48.196Z
- **Objetivo (URL):** `http://localhost:3000`
- **Modo:** `stress`
- **Hardware local:** 16 núcleos CPU | 31.9 GB RAM | Node v24.16.0 (win32)

## 1. Veredicto de Capacidad (¿Cuántos usuarios simultáneos soporta?)

> **Capacidad máxima saludable (SLA p95 <= 3,000 ms y error < 5%):** **25 usuarios concurrentes activos (VUs)**
> **Punto de quiebre / degradación detectado:** **50 VUs** (p95=3016.8ms, error=0%)

## 2. Escalado HTTP de Todas las APIs (CA-01)

- **Rutas de lectura cubiertas en barrido inicial:** 62/62 respondieron OK (<400)
- **Muestras de archivo ausentes (404 esperado):** 1.
- **Endpoints más lentos en barrido:** `/api/attendance` (5904.4 ms), `/api/payroll/social-benefits` (4112.1 ms), `/api/ple/[book]` (2770.2 ms), `/api/me` (2697.1 ms), `/api/sales` (2514.3 ms)

| VUs | Requests | RPS | p50 (ms) | p95 (ms) | p99 (ms) | Max (ms) | Error % | SLA |
| :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **10** | 163 | 14.8 | 470.6 | 1632.4 | 1821 | 2064.8 | 0% | PASA |
| **25** | 351 | 22.6 | 483.3 | 2474.2 | 5471.6 | 5665 | 0% | PASA |
| **50** | 489 | 32.1 | 731.6 | 3016.8 | 5729.6 | 6881.5 | 0% | QUIEBRE |
| **100** | 559 | 36.7 | 1683 | 3559.5 | 7183.1 | 10002.5 | 0.18% | QUIEBRE |
| **150** | 612 | 37.6 | 2555.5 | 4400.2 | 8056.1 | 10005.2 | 0.49% | QUIEBRE |
| **200** | 666 | 40.2 | 3341.5 | 4953.5 | 8993.6 | 10004.3 | 0.75% | QUIEBRE |
| **300** | 763 | 46.1 | 4989.9 | 6835.6 | 10000.8 | 10008.5 | 1.44% | QUIEBRE |

### CPU y RAM durante cada escalón (host del generador de carga)
CPU/RAM de este equipo y del proceso Node del generador; no son métricas internas del servidor remoto ni de Neon.

| VUs | CPU promedio / pico | RAM Node RSS promedio / pico | Heap Node pico | RAM libre mínima host |
| :---: | :---: | :---: | :---: | :---: |
| 10 | 13.1% / 27.1% | 82.8 / 87.7 MB | 21.5 MB | 12.71 GB |
| 25 | 18.7% / 44.3% | 94.1 / 98.2 MB | 25.7 MB | 12.34 GB |
| 50 | 24.4% / 52.5% | 102.4 / 111.1 MB | 28.6 MB | 12.67 GB |
| 100 | 31.8% / 55.7% | 107.6 / 111.2 MB | 23.4 MB | 12.62 GB |
| 150 | 28.8% / 51.9% | 109.3 / 114.4 MB | 25.8 MB | 12.75 GB |
| 200 | 30.5% / 63.8% | 115.1 / 120.6 MB | 26.2 MB | 12.69 GB |
| 300 | 30.5% / 60.9% | 125.6 / 132.3 MB | 30.6 MB | 12.75 GB |

- **Concurrencia SSE (`/api/realtime`):** 40/40 clientes simultáneos conectados, 5/5 broadcasts entregados (515.6 ms).

## 3. Concurrencia Asíncrona TypeScript / CPU (CA-02)

- **Ráfaga paralela de Login (`POST /api/auth/login` con `bcryptjs` 12 rounds):**
  - Logins simultáneos: **12**
  - Exitosos / Fallidos: **12 / 0**
  - Throughput CPU auth: **5.32 logins/seg** | p50: **2185.7 ms** | p95: **2253.3 ms**

## 4. Concurrencia a Base de Datos y Recursos Externos (CA-03)

### 4.1. Neon PostgreSQL (Prisma Pool)
| Concurrencia | OK | Error P2024 | Otros | Wall (ms) | p50 (ms) | p95 (ms) |
| :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| 5 | 5 | 0 | 0 | 1025.8 | 1022.4 | 1025.4 |
| 15 | 15 | 0 | 0 | 1034 | 976.8 | 1033.8 |
| 30 | 30 | 0 | 0 | 1023.6 | 114.3 | 966.2 |
| 50 | 50 | 0 | 0 | 355.2 | 218.7 | 354.8 |

### 4.2. Upstash Redis
| Concurrencia | OK | Errores | Wall (ms) | p50 (ms) | p95 (ms) |
| :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| 10 | 10 | 0 | 1234.7 | 1234.3 | 1234.7 |
| 30 | 30 | 0 | 389.3 | 389.2 | 389.2 |
| 60 | 60 | 0 | 216.9 | 216.8 | 216.8 |

### 4.3. AWS S3 / Neon Object Storage
- **Bucket:** `comprobantes`
- **15 HeadBucket paralelos:** 15/15 OK | p50: 377 ms | p95: 381.4 ms

### 4.4. RENIEC / SUNAT (`json.pe`)
- Omitido por defecto para proteger tu cuota de json.pe (ejecuta con --with-reniec para incluir 3 consultas paralelas).
