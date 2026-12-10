# Reporte de Segunda Evaluación: Carga, Estrés y Concurrencia

- **Fecha de ejecución:** 2026-11-11T05:37:24.678Z
- **Objetivo (URL):** `http://localhost:3000`
- **Modo:** `stress`
- **Hardware local:** 12 núcleos CPU | 16 GB RAM | Node v24.22.0 (win32)

## 1. Veredicto de Capacidad (¿Cuántos usuarios simultáneos soporta?)

> **Capacidad máxima saludable (SLA p95 <= 3,000 ms y error < 5%):** **150 usuarios concurrentes activos (VUs)**
> **Punto de quiebre / degradación detectado:** **200 VUs** (p95=3202.6ms, error=0%)

## 2. Escalado HTTP de Todas las APIs (CA-01)

- **Rutas de lectura cubiertas en barrido inicial:** 63/63 respondieron OK (<400)
- **Endpoints más lentos en barrido:** `/api/attendance` (2521.5 ms), `/api/ple/[book]` (1658.6 ms), `/api/me` (1639.7 ms), `/api/general-ledger` (1532.9 ms), `/api/employees` (1453.4 ms)

| VUs | Requests | RPS | p50 (ms) | p95 (ms) | p99 (ms) | Max (ms) | Error % | SLA |
| :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **10** | 209 | 17.6 | 331.5 | 1565.9 | 2076 | 2505.9 | 0% | PASA |
| **25** | 514 | 41.8 | 327.9 | 1751 | 3033.7 | 3169.3 | 0% | PASA |
| **50** | 962 | 78.7 | 330.7 | 1736.4 | 2541.7 | 3316.5 | 0% | PASA |
| **100** | 1491 | 118.5 | 524.1 | 2059.8 | 2658.4 | 3570.5 | 0% | PASA |
| **150** | 1599 | 134.6 | 858.8 | 2588.8 | 3530.8 | 4368.2 | 0% | PASA |
| **200** | 1818 | 138.7 | 935.4 | 3202.6 | 4412.2 | 5350.8 | 0% | QUIEBRE |
| **300** | 1767 | 130.5 | 1552.1 | 4063 | 6519.3 | 8131.7 | 0% | QUIEBRE |

- **Concurrencia SSE (`/api/realtime`):** 40/40 clientes simultáneos conectados, 5/5 broadcasts entregados (128.7 ms).

## 3. Concurrencia Asíncrona TypeScript / CPU (CA-02)

- **Ráfaga paralela de Login (`POST /api/auth/login` con `bcryptjs` 12 rounds):**
  - Logins simultáneos: **12**
  - Exitosos / Fallidos: **12 / 0**
  - Throughput CPU auth: **5.15 logins/seg** | p50: **2167.5 ms** | p95: **2331.8 ms**

## 4. Concurrencia a Base de Datos y Recursos Externos (CA-03)

### 4.1. Neon PostgreSQL (Prisma Pool)
| Concurrencia | OK | Error P2024 | Otros | Wall (ms) | p50 (ms) | p95 (ms) |
| :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| 5 | 5 | 0 | 0 | 994.5 | 981.7 | 994 |
| 15 | 15 | 0 | 0 | 1002.1 | 988 | 1001.9 |
| 30 | 30 | 0 | 0 | 323.9 | 216.2 | 323.6 |
| 50 | 50 | 0 | 0 | 440.3 | 222.1 | 436.1 |

### 4.2. Upstash Redis
| Concurrencia | OK | Errores | Wall (ms) | p50 (ms) | p95 (ms) |
| :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| 10 | 10 | 0 | 709.9 | 709.5 | 709.8 |
| 30 | 30 | 0 | 677.4 | 677.3 | 677.3 |
| 60 | 60 | 0 | 270.4 | 270.3 | 270.4 |

### 4.3. AWS S3 / Neon Object Storage
- **Bucket:** `comprobantes`
- **15 HeadBucket paralelos:** 15/15 OK | p50: 402.4 ms | p95: 406.4 ms

### 4.4. RENIEC / SUNAT (`json.pe`)
- Omitido por defecto para proteger tu cuota de json.pe (ejecuta con --with-reniec para incluir 3 consultas paralelas).
