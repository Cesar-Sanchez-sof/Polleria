-- Identidad ERP para el servidor MCP (MCP-08): vista mínima mcp_identity_v + rol mcp_identity_ro.
-- Para el ADMINISTRADOR de Neon (ver ADMIN_NEON.md). Sin secretos: la contraseña temporal se pega solo en el
-- SQL Editor al ejecutar; nunca se guarda en este archivo.
--
-- Qué hace: crea una vista que expone, SOLO para el usuario piloto 1, su estado (activo, bloqueado), el
-- nombre/estado de su rol y sus códigos de permiso; y un rol de inicio de sesión que SOLO puede leer esa
-- vista. NO toca tablas, datos, usuarios ni permisos existentes: solo crea esos dos objetos nuevos.
-- Esquema contrastado con prisma/schema.prisma (app_user, role, permission, role_permission).
--
-- Partes:
--   PASO 2: un ÚNICO bloque DO (atómico: si cualquier comprobación o sentencia falla, no queda NADA creado).
--   PASO 3: una consulta de resultados (una fila de booleanos y conteos) para copiar y enviar.
--   Contingencia y reversión: comentadas al final; ejecutar solo si se pide.

-- ============================================================ PASO 1 (opcional): comprobaciones previas
-- Solo lectura. El bloque del PASO 2 las repite y aborta si alguna falla. Esperado: ok = true en las 13 filas
-- (incluye proyecto late-art-19983538 y rama br-tiny-shadow-b59lulx9 del ERP: en otra rama, el bloque no crea nada).
-- [PRECHECK]
SELECT 1 AS orden, 'base_de_datos_neondb' AS comprobacion, current_database() = 'neondb' AS ok
UNION ALL
SELECT 2, 'migracion_igual_o_posterior_20261028120000',
       COALESCE((SELECT max(migration_name) FROM public._prisma_migrations WHERE finished_at IS NOT NULL)
                >= '20261028120000', false)
UNION ALL
SELECT 3, 'doce_columnas_necesarias',
       (SELECT count(*) FROM pg_attribute a
        JOIN pg_class c ON c.oid = a.attrelid JOIN pg_namespace n ON n.oid = c.relnamespace
        WHERE n.nspname = 'public' AND a.attnum > 0 AND NOT a.attisdropped
          AND (c.relname, a.attname) IN (
            ('app_user', 'id'), ('app_user', 'active'), ('app_user', 'locked'), ('app_user', 'role_id'),
            ('role', 'id'), ('role', 'name'), ('role', 'active'), ('role', 'is_system'),
            ('permission', 'id'), ('permission', 'code'),
            ('role_permission', 'role_id'), ('role_permission', 'permission_id'))) = 12
UNION ALL
SELECT 4, 'usuario_piloto_1_activo_no_bloqueado_admin',
       EXISTS (SELECT 1 FROM public.app_user u JOIN public.role r ON r.id = u.role_id
               WHERE u.id = 1 AND u.active AND NOT u.locked AND r.name = 'ADMIN' AND r.active)
UNION ALL
SELECT 5, 'sin_privilegios_public_en_objetos',
       NOT EXISTS (SELECT 1 FROM pg_class c JOIN pg_namespace n ON n.oid = c.relnamespace
                   CROSS JOIN LATERAL aclexplode(COALESCE(c.relacl,
                        acldefault(CASE WHEN c.relkind = 'S' THEN 's'::"char" ELSE 'r'::"char" END, c.relowner))) a
                   WHERE n.nspname = 'public' AND c.relkind IN ('r', 'p', 'v', 'm', 'f', 'S') AND a.grantee = 0)
UNION ALL
SELECT 6, 'sin_privilegios_public_por_columna',
       NOT EXISTS (SELECT 1 FROM pg_attribute att JOIN pg_class c ON c.oid = att.attrelid
                   JOIN pg_namespace n ON n.oid = c.relnamespace CROSS JOIN LATERAL aclexplode(att.attacl) a
                   WHERE n.nspname = 'public' AND att.attacl IS NOT NULL AND a.grantee = 0)
UNION ALL
SELECT 7, 'public_sin_create_en_esquemas',
       NOT EXISTS (SELECT 1 FROM pg_namespace n
                   CROSS JOIN LATERAL aclexplode(COALESCE(n.nspacl, acldefault('n'::"char", n.nspowner))) a
                   WHERE a.grantee = 0 AND a.privilege_type = 'CREATE')
UNION ALL
SELECT 8, 'sin_privilegios_por_defecto_public_inusuales',
       NOT EXISTS (SELECT 1 FROM pg_default_acl d CROSS JOIN LATERAL aclexplode(d.defaclacl) a
                   WHERE a.grantee = 0
                     AND NOT (d.defaclobjtype = 'f' AND a.privilege_type = 'EXECUTE')
                     AND NOT (d.defaclobjtype = 'T' AND a.privilege_type = 'USAGE'))
UNION ALL
SELECT 9, 'sin_security_definer_alcanzables_por_public',
       NOT EXISTS (SELECT 1 FROM pg_proc p JOIN pg_namespace n ON n.oid = p.pronamespace
                   CROSS JOIN LATERAL aclexplode(COALESCE(p.proacl, acldefault('f'::"char", p.proowner))) a
                   WHERE a.grantee = 0 AND a.privilege_type = 'EXECUTE' AND p.prosecdef
                     AND n.nspname NOT IN ('pg_catalog', 'information_schema') AND n.nspname NOT LIKE 'pg_toast%'
                     AND (n.nspname = 'public' OR EXISTS (
                          SELECT 1 FROM aclexplode(COALESCE(n.nspacl, acldefault('n'::"char", n.nspowner))) s
                          WHERE s.grantee = 0 AND s.privilege_type = 'USAGE')))
UNION ALL
SELECT 10, 'rol_mcp_identity_ro_no_existe', NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'mcp_identity_ro')
UNION ALL
SELECT 11, 'vista_mcp_identity_v_no_existe', to_regclass('public.mcp_identity_v') IS NULL
UNION ALL
SELECT 12, 'proyecto_neon_del_erp', current_setting('neon.project_id', true) = 'late-art-19983538'
UNION ALL
SELECT 13, 'rama_neon_del_erp', current_setting('neon.branch_id', true) = 'br-tiny-shadow-b59lulx9'
-- [/PRECHECK]
ORDER BY 1;

-- ============================================================ PASO 2: creación atómica (UN SOLO bloque)
-- ANTES de ejecutar: sustituye la línea de v_temporal por la que te enviaron, p. ej.
--     v_temporal text := 'AbC...';
-- Si no se sustituye, el bloque da error de sintaxis y NO crea nada.
-- v_valido_hasta: fin del piloto (la credencial deja de funcionar ese día; editable).
DO $mcp$
DECLARE
    v_temporal text := <<PEGAR_CONTRASENA_TEMPORAL>>;
    v_valido_hasta text := '2027-03-31';
    v_fallos text;
BEGIN
    -- 2.1 Comprobaciones previas (idénticas al PASO 1). Cualquier fallo aborta sin crear nada.
    SELECT string_agg(comprobacion, ', ' ORDER BY orden) INTO v_fallos FROM (
-- [PRECHECK-EN-BLOQUE]
SELECT 1 AS orden, 'base_de_datos_neondb' AS comprobacion, current_database() = 'neondb' AS ok
UNION ALL
SELECT 2, 'migracion_igual_o_posterior_20261028120000',
       COALESCE((SELECT max(migration_name) FROM public._prisma_migrations WHERE finished_at IS NOT NULL)
                >= '20261028120000', false)
UNION ALL
SELECT 3, 'doce_columnas_necesarias',
       (SELECT count(*) FROM pg_attribute a
        JOIN pg_class c ON c.oid = a.attrelid JOIN pg_namespace n ON n.oid = c.relnamespace
        WHERE n.nspname = 'public' AND a.attnum > 0 AND NOT a.attisdropped
          AND (c.relname, a.attname) IN (
            ('app_user', 'id'), ('app_user', 'active'), ('app_user', 'locked'), ('app_user', 'role_id'),
            ('role', 'id'), ('role', 'name'), ('role', 'active'), ('role', 'is_system'),
            ('permission', 'id'), ('permission', 'code'),
            ('role_permission', 'role_id'), ('role_permission', 'permission_id'))) = 12
UNION ALL
SELECT 4, 'usuario_piloto_1_activo_no_bloqueado_admin',
       EXISTS (SELECT 1 FROM public.app_user u JOIN public.role r ON r.id = u.role_id
               WHERE u.id = 1 AND u.active AND NOT u.locked AND r.name = 'ADMIN' AND r.active)
UNION ALL
SELECT 5, 'sin_privilegios_public_en_objetos',
       NOT EXISTS (SELECT 1 FROM pg_class c JOIN pg_namespace n ON n.oid = c.relnamespace
                   CROSS JOIN LATERAL aclexplode(COALESCE(c.relacl,
                        acldefault(CASE WHEN c.relkind = 'S' THEN 's'::"char" ELSE 'r'::"char" END, c.relowner))) a
                   WHERE n.nspname = 'public' AND c.relkind IN ('r', 'p', 'v', 'm', 'f', 'S') AND a.grantee = 0)
UNION ALL
SELECT 6, 'sin_privilegios_public_por_columna',
       NOT EXISTS (SELECT 1 FROM pg_attribute att JOIN pg_class c ON c.oid = att.attrelid
                   JOIN pg_namespace n ON n.oid = c.relnamespace CROSS JOIN LATERAL aclexplode(att.attacl) a
                   WHERE n.nspname = 'public' AND att.attacl IS NOT NULL AND a.grantee = 0)
UNION ALL
SELECT 7, 'public_sin_create_en_esquemas',
       NOT EXISTS (SELECT 1 FROM pg_namespace n
                   CROSS JOIN LATERAL aclexplode(COALESCE(n.nspacl, acldefault('n'::"char", n.nspowner))) a
                   WHERE a.grantee = 0 AND a.privilege_type = 'CREATE')
UNION ALL
SELECT 8, 'sin_privilegios_por_defecto_public_inusuales',
       NOT EXISTS (SELECT 1 FROM pg_default_acl d CROSS JOIN LATERAL aclexplode(d.defaclacl) a
                   WHERE a.grantee = 0
                     AND NOT (d.defaclobjtype = 'f' AND a.privilege_type = 'EXECUTE')
                     AND NOT (d.defaclobjtype = 'T' AND a.privilege_type = 'USAGE'))
UNION ALL
SELECT 9, 'sin_security_definer_alcanzables_por_public',
       NOT EXISTS (SELECT 1 FROM pg_proc p JOIN pg_namespace n ON n.oid = p.pronamespace
                   CROSS JOIN LATERAL aclexplode(COALESCE(p.proacl, acldefault('f'::"char", p.proowner))) a
                   WHERE a.grantee = 0 AND a.privilege_type = 'EXECUTE' AND p.prosecdef
                     AND n.nspname NOT IN ('pg_catalog', 'information_schema') AND n.nspname NOT LIKE 'pg_toast%'
                     AND (n.nspname = 'public' OR EXISTS (
                          SELECT 1 FROM aclexplode(COALESCE(n.nspacl, acldefault('n'::"char", n.nspowner))) s
                          WHERE s.grantee = 0 AND s.privilege_type = 'USAGE')))
UNION ALL
SELECT 10, 'rol_mcp_identity_ro_no_existe', NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'mcp_identity_ro')
UNION ALL
SELECT 11, 'vista_mcp_identity_v_no_existe', to_regclass('public.mcp_identity_v') IS NULL
UNION ALL
SELECT 12, 'proyecto_neon_del_erp', current_setting('neon.project_id', true) = 'late-art-19983538'
UNION ALL
SELECT 13, 'rama_neon_del_erp', current_setting('neon.branch_id', true) = 'br-tiny-shadow-b59lulx9'
-- [/PRECHECK-EN-BLOQUE]
    ) comprobaciones WHERE NOT ok;
    IF v_fallos IS NOT NULL THEN
        RAISE EXCEPTION 'MCP: comprobaciones previas fallidas: %', v_fallos;
    END IF;

    -- 2.2 Quien ejecuta debe poder crear el rol y la vista (si no, aborta sin crear nada).
    IF NOT (SELECT rolcreaterole OR rolsuper FROM pg_roles WHERE rolname = current_user) THEN
        RAISE EXCEPTION 'MCP: el rol que ejecuta (%) no tiene CREATEROLE; use el rol propietario (p. ej. neondb_owner)', current_user;
    END IF;
    IF NOT has_schema_privilege('public', 'CREATE') THEN
        RAISE EXCEPTION 'MCP: el rol que ejecuta no puede crear objetos en el esquema public';
    END IF;
    IF NOT has_schema_privilege('public', 'USAGE WITH GRANT OPTION') THEN
        RAISE EXCEPTION 'MCP: el rol que ejecuta no puede conceder USAGE sobre el esquema public';
    END IF;
    IF NOT (has_table_privilege('public.app_user', 'SELECT') AND has_table_privilege('public.role', 'SELECT')
            AND has_table_privilege('public.permission', 'SELECT')
            AND has_table_privilege('public.role_permission', 'SELECT')) THEN
        RAISE EXCEPTION 'MCP: el rol que ejecuta no puede leer app_user, role, permission y role_permission';
    END IF;
    IF length(v_temporal) < 20 OR v_temporal ~ '(.)\1\1' THEN
        RAISE EXCEPTION 'MCP: contraseña temporal inválida (mínimo 20 caracteres, sin 3 iguales seguidos)';
    END IF;

    -- 2.3 Vista mínima, solo para el usuario piloto 1 (se ejecuta con los privilegios de su propietario).
    CREATE VIEW public.mcp_identity_v WITH (security_barrier = true) AS
-- [VIEW-SELECT]
SELECT u.id                                                                   AS user_id,
       u.active                                                               AS user_active,
       u.locked                                                               AS user_locked,
       r.name                                                                 AS role_name,
       r.active                                                               AS role_active,
       r.is_system                                                            AS role_is_system,
       COALESCE(array_agg(p.code ORDER BY p.code) FILTER (WHERE p.code IS NOT NULL), '{}')::text[] AS permission_codes
FROM public.app_user u
JOIN public.role r ON r.id = u.role_id
LEFT JOIN public.role_permission rp ON rp.role_id = r.id
LEFT JOIN public.permission p ON p.id = rp.permission_id
WHERE u.id = ANY (ARRAY[1]::int[])
GROUP BY u.id, u.active, u.locked, r.name, r.active, r.is_system
-- [/VIEW-SELECT]
    ;
    REVOKE ALL ON public.mcp_identity_v FROM PUBLIC;

    -- 2.4 Rol de inicio de sesión: sin herencia, pocas conexiones, caduca al fin del piloto.
    EXECUTE format(
        'CREATE ROLE mcp_identity_ro WITH LOGIN NOINHERIT NOSUPERUSER NOCREATEDB NOCREATEROLE NOREPLICATION '
        'NOBYPASSRLS CONNECTION LIMIT 2 VALID UNTIL %L PASSWORD %L', v_valido_hasta, v_temporal);
    GRANT USAGE ON SCHEMA public TO mcp_identity_ro;
    GRANT SELECT ON public.mcp_identity_v TO mcp_identity_ro;
    ALTER ROLE mcp_identity_ro SET default_transaction_read_only = on;
    ALTER ROLE mcp_identity_ro SET statement_timeout = '3s';
    ALTER ROLE mcp_identity_ro SET lock_timeout = '1s';
    ALTER ROLE mcp_identity_ro SET idle_in_transaction_session_timeout = '5s';
    ALTER ROLE mcp_identity_ro SET search_path = public, pg_catalog;

    -- 2.5 Comprobaciones posteriores, ANTES de terminar: si alguna falla, se revierte todo lo anterior.
    IF NOT has_table_privilege('mcp_identity_ro', 'public.mcp_identity_v', 'SELECT') THEN
        RAISE EXCEPTION 'MCP: el rol nuevo no puede leer la vista';
    END IF;
    IF EXISTS (SELECT 1 FROM pg_class c JOIN pg_namespace n ON n.oid = c.relnamespace
               WHERE n.nspname NOT IN ('pg_catalog', 'information_schema') AND n.nspname NOT LIKE 'pg_toast%'
                 AND c.relkind IN ('r', 'p', 'v', 'm', 'f', 'S')
                 AND c.oid <> 'public.mcp_identity_v'::regclass
                 AND has_schema_privilege('mcp_identity_ro', n.oid, 'USAGE')
                 AND (has_table_privilege('mcp_identity_ro', c.oid, 'SELECT')
                      OR has_any_column_privilege('mcp_identity_ro', c.oid, 'SELECT'))) THEN
        RAISE EXCEPTION 'MCP: el rol nuevo puede leer otros objetos además de la vista';
    END IF;
    IF EXISTS (SELECT 1 FROM pg_class c JOIN pg_namespace n ON n.oid = c.relnamespace
               WHERE n.nspname NOT IN ('pg_catalog', 'information_schema') AND n.nspname NOT LIKE 'pg_toast%'
                 AND c.relkind IN ('r', 'p', 'v', 'm', 'f')
                 AND has_table_privilege('mcp_identity_ro', c.oid, 'INSERT,UPDATE,DELETE,TRUNCATE')) THEN
        RAISE EXCEPTION 'MCP: el rol nuevo tiene privilegios de escritura';
    END IF;
    IF has_schema_privilege('mcp_identity_ro', 'public', 'CREATE')
       OR has_database_privilege('mcp_identity_ro', current_database(), 'CREATE') THEN
        RAISE EXCEPTION 'MCP: el rol nuevo puede crear objetos';
    END IF;
    IF EXISTS (SELECT 1 FROM pg_proc p JOIN pg_namespace n ON n.oid = p.pronamespace
               WHERE p.prosecdef AND n.nspname NOT IN ('pg_catalog', 'information_schema')
                 AND has_schema_privilege('mcp_identity_ro', n.oid, 'USAGE')
                 AND has_function_privilege('mcp_identity_ro', p.oid, 'EXECUTE')) THEN
        RAISE EXCEPTION 'MCP: el rol nuevo puede ejecutar funciones SECURITY DEFINER';
    END IF;
    IF EXISTS (SELECT 1 FROM pg_auth_members m JOIN pg_roles r ON r.oid = m.member
               WHERE r.rolname = 'mcp_identity_ro') THEN
        RAISE EXCEPTION 'MCP: el rol nuevo pertenece a otro rol';
    END IF;
    IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'mcp_identity_ro'
               AND (rolsuper OR rolinherit OR rolcreaterole OR rolcreatedb OR rolreplication OR rolbypassrls)) THEN
        RAISE EXCEPTION 'MCP: el rol nuevo tiene atributos no permitidos';
    END IF;
    IF (SELECT count(*) FROM public.mcp_identity_v) <> 1
       OR NOT EXISTS (SELECT 1 FROM public.mcp_identity_v WHERE user_id = 1 AND user_active AND NOT user_locked
                      AND role_name = 'ADMIN' AND role_active) THEN
        RAISE EXCEPTION 'MCP: la vista no devuelve exactamente al usuario piloto 1 autorizado';
    END IF;

    RAISE NOTICE 'MCP: vista y rol creados y verificados';
END
$mcp$;

-- ============================================================ PASO 3: resultados (copiar y enviar esta fila)
-- Esperado: 1 | 1 | t | f | f | f | f | f | f | 2 | 2027-03-31 ... | 5 | 1
SELECT (SELECT count(*) FROM pg_roles WHERE rolname = 'mcp_identity_ro')                       AS rol_creado,
       (SELECT count(*) FROM pg_views WHERE schemaname = 'public' AND viewname = 'mcp_identity_v') AS vista_creada,
       has_table_privilege('mcp_identity_ro', 'public.mcp_identity_v', 'SELECT')                AS lee_vista,
       has_table_privilege('mcp_identity_ro', 'public.app_user', 'SELECT')                      AS lee_app_user,
       has_table_privilege('mcp_identity_ro', 'public.role_permission', 'SELECT')               AS lee_role_permission,
       has_table_privilege('mcp_identity_ro', 'public.mcp_identity_v', 'INSERT')                AS escribe_vista,
       has_schema_privilege('mcp_identity_ro', 'public', 'CREATE')                              AS crea_en_public,
       (SELECT rolsuper OR rolinherit OR rolcreaterole FROM pg_roles WHERE rolname = 'mcp_identity_ro') AS atributos_amplios,
       (SELECT count(*) > 0 FROM pg_auth_members m JOIN pg_roles r ON r.oid = m.member
        WHERE r.rolname = 'mcp_identity_ro')                                                   AS pertenece_a_otro_rol,
       (SELECT rolconnlimit FROM pg_roles WHERE rolname = 'mcp_identity_ro')                    AS limite_conexiones,
       (SELECT rolvaliduntil FROM pg_roles WHERE rolname = 'mcp_identity_ro')                   AS valido_hasta,
       (SELECT cardinality(setconfig) FROM pg_db_role_setting s JOIN pg_roles r ON r.oid = s.setrole
        WHERE r.rolname = 'mcp_identity_ro' AND s.setdatabase = 0)                             AS ajustes_del_rol,
       (SELECT count(*) FROM public.mcp_identity_v)                                             AS filas_vista;

-- ============================================================ CONTINGENCIA (solo si se le pide en la misma sesión)
-- Si nuestra autorrotación falla, fije una contraseña DEFINITIVA (generada por usted, ≥ 20 caracteres
-- aleatorios) y entréguela por un canal seguro. Quedará en el historial del SQL Editor (ver ADMIN_NEON.md).
-- ALTER ROLE mcp_identity_ro PASSWORD <<PEGAR_CONTRASENA_DEFINITIVA_ENTRE_COMILLAS>>;

-- ============================================================ REVERSIÓN (solo si se le pide)
-- Elimina únicamente los dos objetos nuevos, de forma atómica. No afecta a nada existente.
-- DO $revertir$
-- BEGIN
--     DROP VIEW IF EXISTS public.mcp_identity_v;
--     IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'mcp_identity_ro') THEN
--         REVOKE ALL ON SCHEMA public FROM mcp_identity_ro;
--         DROP ROLE mcp_identity_ro;
--     END IF;
-- END
-- $revertir$;
