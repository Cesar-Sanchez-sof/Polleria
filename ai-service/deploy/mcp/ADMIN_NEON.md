# Neon: rol de identidad para el servidor MCP (una sola sesión, ~15 min)

**Qué se pide:** crear una vista de solo lectura (`mcp_identity_v`) y un rol (`mcp_identity_ro`) que **solo** puede leer esa vista. Los dos objetos son nuevos: no se modifica ninguna tabla, dato, usuario ni permiso existente.

**Qué necesita:**
- acceso al proyecto del ERP en Neon Console, con un rol que tenga `CREATEROLE`, como `neondb_owner`;
- el archivo `mcp_identity.sql`;
- la **contraseña temporal** que le enviaremos aparte.

**No cree el rol desde la consola:** los roles creados en la interfaz de Neon reciben `neon_superuser`. Debe crearse con el SQL.

## Pasos

1. **Proyecto, rama y base.** En **SQL Editor**, seleccione la rama de producción del ERP y la base **`neondb`**. Use un rol propietario, por ejemplo `neondb_owner`.

2. **(Opcional) Comprobaciones previas.** Ejecute solo la consulta del **PASO 1**.
   - *Esperado:* 13 filas con `ok = true`. Las filas 12 y 13 confirman el proyecto `late-art-19983538` y la rama `br-tiny-shadow-b59lulx9`. En cualquier otro proyecto o rama, el PASO 2 aborta sin crear nada.
   - *Si alguna da `false`:* no continúe y envíenos la tabla. No modifique nada para "arreglarla".

3. **Pegar la contraseña temporal.** En el **PASO 2**, sustituya la línea que contiene `<<PEGAR_CONTRASENA_TEMPORAL>>` por la línea completa que le enviamos, que tiene esta forma: `v_temporal text := '…';`.
   - Si se olvida, el bloque falla por sintaxis y **no crea nada**.

4. **Ejecutar el PASO 2 (un único bloque `DO`).** Es **atómico**: comprueba el entorno, crea la vista y el rol, verifica los permisos del rol nuevo y, ante **cualquier** error, deshace todo.
   - *Esperado:* el aviso `MCP: vista y rol creados y verificados`.
   - *Si da error:* copie el mensaje literal (empieza por `MCP:`, o es un error de PostgreSQL) y envíenoslo. No quedará nada creado, así que puede reintentarse después sin limpiar nada.
   - *Error frecuente:* `no tiene CREATEROLE`. Repita el paso con el rol propietario.

5. **Ejecutar el PASO 3 y enviarnos la fila.**
   - *Esperado:* `rol_creado = 1`, `vista_creada = 1`, `lee_vista = t`, `limite_conexiones = 2`, `ajustes_del_rol = 5`, `filas_vista = 1`, y `false` en `lee_app_user`, `lee_role_permission`, `escribe_vista`, `crea_en_public`, `atributos_amplios` y `pertenece_a_otro_rol`.
   - La fila no contiene contraseñas ni datos personales.

6. **Esperar unos 10 minutos.** En ese tiempo, nosotros cambiaremos la contraseña temporal por una definitiva que **solo conoce el servidor MCP** (el rol cambia su propia contraseña con TLS verificado) y comprobaremos los permisos efectivos. Le confirmaremos el resultado.

7. **Contingencia, solo si se la pedimos en esa misma sesión.** Si Neon impidiera ese cambio:
   1. genere una contraseña aleatoria de 20 caracteres o más con un gestor de contraseñas;
   2. ejecute la línea comentada de **CONTINGENCIA**, sustituyendo el marcador por la contraseña entre comillas simples;
   3. entréguenosla por un canal seguro (gestor de contraseñas compartido o mensaje cifrado), **nunca** por un chat o correo sin cifrar.

## Avisos

- **Historial del SQL Editor:** conservará la contraseña temporal. Queda inválida en cuanto rotamos la credencial, en el paso 6. Si se usa la contingencia, también conservará la definitiva: en ese caso puede borrar esa entrada del historial.
- **Caducidad:** el rol caduca el `2027-03-31` (fin del piloto). Después de esa fecha deja de poder iniciar sesión sin hacer nada más.
- **Reversión:** el bloque comentado **REVERSIÓN** elimina solo la vista y el rol, de forma atómica. Úselo únicamente si se lo pedimos.
- **No reutilice** ninguna de estas contraseñas en otro sistema.
