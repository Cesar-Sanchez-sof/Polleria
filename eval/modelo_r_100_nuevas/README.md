# Evaluación de 100 preguntas nuevas

El conjunto contiene 100 casos y 20 intenciones diferentes por módulo: ventas,
compras, inventario, caja y contabilidad. Cinco intenciones de cada módulo se
refieren a cada mes, de agosto a noviembre de 2026. `entrada.json` contiene
únicamente lo que pueden ver los modelos. `referencias.json` contiene las
consultas SQL Gold y sus resultados; no debe incorporarse al prompt ni a la
recuperación de los modelos.

Las referencias se calcularon antes de ejecutar cualquier modelo, en una única
transacción `REPEATABLE READ READ ONLY` de la base configurada como
`DATABASE_URL_READONLY`. `meta.json` registra el instante, identificador de
instantánea, recuentos y huellas SHA-256 de las tablas públicas accesibles. El
sello fija las **referencias calculadas**, no una copia física de la base. El
verificador exige que el contenido siga idéntico antes y después de cada
corrida; si detecta cambios, esa corrida no se compara como válida.

`control_contaminacion.json` compara cada pregunta con el benchmark de 350 y
los conjuntos anteriores. Ninguna superó similitud 0,85 ni Jaccard 0,70. El
constructor también comprueba que cada módulo tenga 20 textos distintos tras
quitar el periodo y que no se repitan las consultas Gold dentro del módulo.

## Antes de ejecutar

Desde este directorio, verificar el sello con PowerShell:

```powershell
Get-Content SELLO.sha256 | ForEach-Object {
  $hash, $nombre = $_ -split '  ', 2
  if ((Get-FileHash -Algorithm SHA256 $nombre).Hash.ToLower() -ne $hash) {
    throw "Sello inválido: $nombre"
  }
}
```

Antes de cada corrida se comprueba el sello y se ejecutan las 100 referencias
contra la base configurada. El evaluador se detiene si cambió algún resultado,
un recuento de tablas o el SHA-256 de cualquier tabla pública accesible al rol
de solo lectura. También verifica que `ai-service` y `agents-service` usen el
mismo endpoint. No guarda datos de las tablas en el control, solo huellas.

## Ejecuciones

Arranca XiYanSQL en WSL en una terminal. Usa el mismo modo que se evaluará:

```powershell
cd ai-service
powershell -ExecutionPolicy Bypass -File scripts\perf\iniciar_xiyan.ps1 -Adaptador v17 -Warmup
```

En otra terminal, desde la raíz del repositorio, ejecuta los 100 casos con el
adaptador LoRA:

```powershell
powershell -ExecutionPolicy Bypass -File eval\modelo_r_100_nuevas\ejecutar_model_r_100.ps1 -Modelo lora
```

Luego detén el servidor XiYanSQL y arráncalo en modo base, sin cargar LoRA:

```powershell
powershell -ExecutionPolicy Bypass -File ai-service\scripts\perf\iniciar_xiyan.ps1 -Adaptador base -Warmup
```

En otra terminal, ejecuta la misma entrada y el mismo pipeline de Modelo R:

```powershell
powershell -ExecutionPolicy Bypass -File eval\modelo_r_100_nuevas\ejecutar_model_r_100.ps1 -Modelo base
```

Evalúa ambos proveedores de agentes con el SQL Gold sellado, que se mantiene
fuera del prompt:

```powershell
powershell -ExecutionPolicy Bypass -File eval\modelo_r_100_nuevas\ejecutar_agentes.ps1 -Proveedor all -Reporte 100
```

Los resultados se guardan en directorios separados bajo
`eval/sql/results/modelo_r_100_lora`, `modelo_r_100_base` y
`eval/modelo_r_100_nuevas/resultados/agentes`. `-Solo N100-001` sirve para una
comprobación operativa puntual. En los agentes, `-Desde` y `-Limite` permiten
reanudar tandas usando el mismo número de reporte.

La configuración del servidor admite el identificador
`xiyansql_base_sin_lora`: carga el modelo base cuantizado con el mismo perfil y
plantilla. El evaluador EX exige igual número de columnas y filas, compara los
valores ignorando alias y orden de filas, e incluye fallos dentro del total. La
carga real del modelo requiere un entorno de inferencia con CUDA.

Ya se publicaron cinco corridas con adaptador y una sin adaptador para la
primera versión del conjunto (commit `7c4bc0a`). Sus resultados y hashes
están en [el informe publicado](../sql/results/publicado/modelo_r_100_nuevas/README.md).
La versión diversificada de este directorio tiene otros hashes y requiere
sus propias corridas. No se deben mezclar ambas evaluaciones.

No volver a ejecutar `construir_conjunto.py` después del sellado: recalcularía
las referencias con otra instantánea.
