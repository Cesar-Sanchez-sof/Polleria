# Evaluación de 100 preguntas nuevas

El conjunto contiene 100 casos, 20 de cada módulo: ventas, compras, inventario,
caja y contabilidad. `entrada.json` contiene únicamente lo que pueden ver los
modelos. `referencias.json` contiene las consultas SQL Gold y sus resultados;
no debe incorporarse al prompt ni a la recuperación de los modelos.

Las referencias se calcularon antes de ejecutar cualquier modelo, en una única
transacción `REPEATABLE READ READ ONLY` de la base configurada como
`DATABASE_URL_READONLY`. `meta.json` registra el instante, identificador de
instantánea y recuentos por tabla. La base anterior `erp_congelada` no estaba
disponible; el sello fija las **referencias calculadas**, pero no conserva una
copia física de la base. Una ejecución futura debe usar una réplica con los
mismos datos para que la exactitud por ejecución SQL sea comparable.

`control_contaminacion.json` compara cada pregunta con el benchmark de 350 y
los conjuntos anteriores. Ninguna superó similitud 0,85 ni Jaccard 0,70. Las
cuatro variantes mensuales de cada operación son casos diferentes por periodo;
la comparación interna entre esas variantes no se usa para excluirlas, como
ocurre en el benchmark de 350 casos.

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

Usar exactamente los 100 registros de `entrada.json`, con la misma semilla
`20261215` y sin acceso a `referencias.json`, en tres corridas: Modelo R con
adaptador, XiYanSQL base sin adaptador y los agentes. Guardar para cada ID la
respuesta, SQL generado, resultado de ejecución, errores, duración, versión y
configuración del modelo. Comparar las filas ejecutadas con `referencias.json`
mediante el mismo criterio EX en las tres corridas y reportar los 100 IDs,
incluidos errores y abstenciones. No se ha iniciado ninguna corrida.

No volver a ejecutar `construir_conjunto.py` después del sellado: recalcularía
las referencias con otra instantánea.
