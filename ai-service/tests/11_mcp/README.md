# 11 · MCP de Modelo R (OAuth, claves demo e identidad)

- **Tipo:** Integración y seguridad (mocks)
- **Objetivo:** Verificar el servidor MCP de Modelo R: herramientas de solo lectura y estrictas, identidad que el cliente no puede suplantar, límites previos a FastAPI, OAuth de WorkOS con metadatos y audiencia exactos, y claves demo independientes y revocables sin reinicio.
- **Entorno:** Mocks: tests/guards.py bloquea red, base de datos y variables sensibles; modelos y servicios simulados con dobles de prueba. Sin costo ni servicios externos.

## Resultado de la última ejecución

[`resultados/11_mcp.html`](resultados/11_mcp.html) · 2026-12-08 21:59 -0500 · rama feature/mcp-modelo-r · commit base 7f67091 · con cambios locales sin commit en ai-service

| Funciones | Casos | Aprobados | Fallidos | Omitidos | Duración |
|---|---|---|---|---|---|
| 8 | 8 | 8 | 0 | 0 | 1.6 s |

Evidencias: [`salida_terminal.txt`](resultados/salida_terminal.txt) · [`junit.xml`](resultados/junit.xml) · [`metadatos.json`](resultados/metadatos.json)

## Funciones seleccionadas

| Función | Archivo | Líneas | Qué verifica |
|---|---|---|---|
| `test_tools_are_read_only_and_strict` | `11_mcp/test_mcp_server.py` | [L232–L242](test_mcp_server.py#L232-L242) | Las herramientas son de solo lectura y rechazan argumentos no declarados. |
| `test_identity_cannot_be_supplied_by_the_client` | `11_mcp/test_mcp_server.py` | [L267–L272](test_mcp_server.py#L267-L272) | El cliente no puede indicar usuario, rol ni módulos. |
| `test_rate_limit_stops_before_fastapi` | `11_mcp/test_mcp_server.py` | [L320–L326](test_mcp_server.py#L320-L326) | El límite de consultas actúa antes de llegar a FastAPI. |
| `test_without_token_401_with_resource_metadata` | `11_mcp/test_mcp_auth.py` | [L397–L403](test_mcp_auth.py#L397-L403) | Sin token: 401 con los metadatos del recurso OAuth. |
| `test_unmapped_or_spoofing_users_are_denied` | `11_mcp/test_mcp_auth.py` | [L423–L429](test_mcp_auth.py#L423-L429) | Usuarios no mapeados o suplantados se rechazan. |
| `test_audience_and_issuer_must_match_exactly` | `11_mcp/test_mcp_public.py` | [L256–L269](test_mcp_public.py#L256-L269) | La audiencia y el emisor OAuth deben coincidir exactamente. |
| `test_una_clave_no_obtiene_permisos_de_otra` | `11_mcp/test_mcp_claves_demo.py` | [L108–L113](test_mcp_claves_demo.py#L108-L113) | Una clave demo no obtiene los permisos de otra. |
| `test_desactivar_y_revocar_surten_efecto_sin_reiniciar` | `11_mcp/test_mcp_claves_demo.py` | [L115–L119](test_mcp_claves_demo.py#L115-L119) | Desactivar y revocar una clave surte efecto sin reiniciar. |

## Ejecutar (PowerShell, desde la raíz del repositorio)

Ejecutar el grupo, ver la salida y regenerar el reporte:
```powershell
python ai-service\scripts\pruebas\generar_reportes.py 11 --mostrar
```
Solo pytest, con los node IDs exactos:
```powershell
cd ai-service; $env:PYTHONPATH='src;.'; .\.venv-mcp\Scripts\python.exe -m pytest tests/11_mcp/test_mcp_server.py::ServerTests::test_tools_are_read_only_and_strict tests/11_mcp/test_mcp_server.py::ServerTests::test_identity_cannot_be_supplied_by_the_client tests/11_mcp/test_mcp_server.py::ServerTests::test_rate_limit_stops_before_fastapi tests/11_mcp/test_mcp_auth.py::OAuthHttpFlowTests::test_without_token_401_with_resource_metadata tests/11_mcp/test_mcp_auth.py::OAuthHttpFlowTests::test_unmapped_or_spoofing_users_are_denied tests/11_mcp/test_mcp_public.py::PublicHttpTests::test_audience_and_issuer_must_match_exactly tests/11_mcp/test_mcp_claves_demo.py::DemoKeysFlowTests::test_una_clave_no_obtiene_permisos_de_otra tests/11_mcp/test_mcp_claves_demo.py::DemoKeysFlowTests::test_desactivar_y_revocar_surten_efecto_sin_reiniciar -v --durations=0
```

## Archivos de esta carpeta

Los archivos se conservan completos. Además de las funciones seleccionadas contienen pruebas complementarias de la misma funcionalidad, que se ejecutan con toda la suite.

- [`test_mcp_auth.py`](test_mcp_auth.py): 26 funciones de prueba (2 seleccionadas)
- [`test_mcp_claves_demo.py`](test_mcp_claves_demo.py): 10 funciones de prueba (2 seleccionadas)
- [`test_mcp_public.py`](test_mcp_public.py): 23 funciones de prueba (1 seleccionadas)
- [`test_mcp_server.py`](test_mcp_server.py): 24 funciones de prueba (3 seleccionadas)

<details><summary>Otras 75 pruebas de estos archivos</summary>

| Función | Archivo | Líneas |
|---|---|---|
| `test_valid_user_token` | `test_mcp_auth.py` | [L149–L152](test_mcp_auth.py#L149-L152) |
| `test_rejected_tokens` | `test_mcp_auth.py` | [L154–L180](test_mcp_auth.py#L154-L180) |
| `test_unavailable_jwks_denies` | `test_mcp_auth.py` | [L182–L186](test_mcp_auth.py#L182-L186) |
| `test_logs_never_contain_the_token` | `test_mcp_auth.py` | [L188–L193](test_mcp_auth.py#L188-L193) |
| `test_admin_user_gets_modules` | `test_mcp_auth.py` | [L200–L207](test_mcp_auth.py#L200-L207) |
| `test_modules_follow_real_permissions` | `test_mcp_auth.py` | [L209–L211](test_mcp_auth.py#L209-L211) |
| `test_denied_identities` | `test_mcp_auth.py` | [L213–L229](test_mcp_auth.py#L213-L229) |
| `test_neon_failure_denies` | `test_mcp_auth.py` | [L231–L233](test_mcp_auth.py#L231-L233) |
| `test_absent_means_disabled_and_full_loads` | `test_mcp_auth.py` | [L246–L251](test_mcp_auth.py#L246-L251) |
| `test_invalid_configurations` | `test_mcp_auth.py` | [L253–L264](test_mcp_auth.py#L253-L264) |
| `test_http_server_never_starts_with_partial_or_public_oauth` | `test_mcp_auth.py` | [L266–L274](test_mcp_auth.py#L266-L274) |
| `test_local_loopback_loads_and_hides_the_connection` | `test_mcp_auth.py` | [L298–L301](test_mcp_auth.py#L298-L301) |
| `test_rejected_configurations` | `test_mcp_auth.py` | [L303–L316](test_mcp_auth.py#L303-L316) |
| `test_server_never_starts_with_temporal_source_and_public_audience` | `test_mcp_auth.py` | [L318–L324](test_mcp_auth.py#L318-L324) |
| `test_fixed_query_without_sensitive_columns` | `test_mcp_auth.py` | [L326–L333](test_mcp_auth.py#L326-L333) |
| `test_resolver_uses_fixed_query_with_pilot_filter` | `test_mcp_auth.py` | [L335–L340](test_mcp_auth.py#L335-L340) |
| `test_temporal_denials_and_neon_down` | `test_mcp_auth.py` | [L342–L352](test_mcp_auth.py#L342-L352) |
| `test_invalid_tokens_never_reach_tools` | `test_mcp_auth.py` | [L405–L409](test_mcp_auth.py#L405-L409) |
| `test_authorized_user_queries_with_erp_identity` | `test_mcp_auth.py` | [L411–L421](test_mcp_auth.py#L411-L421) |
| `test_neon_down_denies` | `test_mcp_auth.py` | [L431–L435](test_mcp_auth.py#L431-L435) |
| `test_rate_limit_is_per_user` | `test_mcp_auth.py` | [L437–L441](test_mcp_auth.py#L437-L441) |
| `test_host_and_origin_checked_before_oauth` | `test_mcp_auth.py` | [L443–L458](test_mcp_auth.py#L443-L458) |
| `test_metadata_host_check` | `test_mcp_auth.py` | [L460–L465](test_mcp_auth.py#L460-L465) |
| `test_estado_mcp_reports_oauth_mode` | `test_mcp_auth.py` | [L479–L481](test_mcp_auth.py#L479-L481) |
| `test_sin_autenticacion_401_con_metadatos_oauth` | `test_mcp_claves_demo.py` | [L86–L89](test_mcp_claves_demo.py#L86-L89) |
| `test_claves_invalidas_nunca_llegan_a_las_herramientas` | `test_mcp_claves_demo.py` | [L91–L95](test_mcp_claves_demo.py#L91-L95) |
| `test_clave_activa_lista_herramientas_y_consulta_con_su_identidad` | `test_mcp_claves_demo.py` | [L97–L106](test_mcp_claves_demo.py#L97-L106) |
| `test_caducidad_durante_la_sesion` | `test_mcp_claves_demo.py` | [L121–L125](test_mcp_claves_demo.py#L121-L125) |
| `test_oauth_workos_sigue_igual` | `test_mcp_claves_demo.py` | [L127–L133](test_mcp_claves_demo.py#L127-L133) |
| `test_bloqueo_tras_rafaga_de_claves_incorrectas` | `test_mcp_claves_demo.py` | [L135–L139](test_mcp_claves_demo.py#L135-L139) |
| `test_almacen_rechaza_identidades_piloto_y_modulos_desconocidos` | `test_mcp_claves_demo.py` | [L141–L147](test_mcp_claves_demo.py#L141-L147) |
| `test_registros_sin_claves` | `test_mcp_claves_demo.py` | [L149–L152](test_mcp_claves_demo.py#L149-L152) |
| `test_disabled_by_default_keeps_local_profile` | `test_mcp_public.py` | [L80–L87](test_mcp_public.py#L80-L87) |
| `test_public_audience_requires_the_flag` | `test_mcp_public.py` | [L89–L93](test_mcp_public.py#L89-L93) |
| `test_enabled_public_profile` | `test_mcp_public.py` | [L95–L103](test_mcp_public.py#L95-L103) |
| `test_flag_from_operator_file` | `test_mcp_public.py` | [L105–L108](test_mcp_public.py#L105-L108) |
| `test_rejected_public_configurations` | `test_mcp_public.py` | [L110–L130](test_mcp_public.py#L110-L130) |
| `test_audience_must_be_exact_https` | `test_mcp_public.py` | [L132–L136](test_mcp_public.py#L132-L136) |
| `test_temporal_source_is_rejected` | `test_mcp_public.py` | [L138–L147](test_mcp_public.py#L138-L147) |
| `test_server_never_starts_public_audience_with_flag_off` | `test_mcp_public.py` | [L151–L157](test_mcp_public.py#L151-L157) |
| `test_enabled_profile_serves_with_exact_host` | `test_mcp_public.py` | [L159–L176](test_mcp_public.py#L159-L176) |
| `test_authorized_query_through_public_host` | `test_mcp_public.py` | [L224–L230](test_mcp_public.py#L224-L230) |
| `test_metadata_announces_the_exact_public_resource` | `test_mcp_public.py` | [L232–L238](test_mcp_public.py#L232-L238) |
| `test_host_rejected_before_oauth` | `test_mcp_public.py` | [L240–L247](test_mcp_public.py#L240-L247) |
| `test_origin_rejected_before_oauth` | `test_mcp_public.py` | [L249–L254](test_mcp_public.py#L249-L254) |
| `test_identity_is_enforced` | `test_mcp_public.py` | [L271–L280](test_mcp_public.py#L271-L280) |
| `test_only_mcp_and_discovery_routes` | `test_mcp_public.py` | [L282–L290](test_mcp_public.py#L282-L290) |
| `test_health_only_on_loopback_host` | `test_mcp_public.py` | [L292–L294](test_mcp_public.py#L292-L294) |
| `test_global_gate_before_oauth` | `test_mcp_public.py` | [L296–L306](test_mcp_public.py#L296-L306) |
| `test_per_user_query_limit_still_applies` | `test_mcp_public.py` | [L308–L315](test_mcp_public.py#L308-L315) |
| `test_window_and_inflight` | `test_mcp_public.py` | [L319–L329](test_mcp_public.py#L319-L329) |
| `test_local_app_has_no_gate_and_accepts_loopback_hosts` | `test_mcp_public.py` | [L333–L337](test_mcp_public.py#L333-L337) |
| `test_success_and_backend_failure_share_trace_with_fastapi` | `test_mcp_public.py` | [L365–L377](test_mcp_public.py#L365-L377) |
| `test_rejections_before_fastapi_have_trace` | `test_mcp_public.py` | [L379–L397](test_mcp_public.py#L379-L397) |
| `test_defaults_and_secrets_hidden` | `test_mcp_server.py` | [L105–L111](test_mcp_server.py#L105-L111) |
| `test_only_local_backend` | `test_mcp_server.py` | [L113–L117](test_mcp_server.py#L113-L117) |
| `test_invalid_values_fail_without_echoing_them` | `test_mcp_server.py` | [L119–L132](test_mcp_server.py#L119-L132) |
| `test_module_subset` | `test_mcp_server.py` | [L134–L135](test_mcp_server.py#L134-L135) |
| `test_user_id_from_operator_file_and_failing_variable_named` | `test_mcp_server.py` | [L137–L153](test_mcp_server.py#L137-L153) |
| `test_query_follows_the_proxy_security_path` | `test_mcp_server.py` | [L157–L175](test_mcp_server.py#L157-L175) |
| `test_signature_is_only_valid_for_the_mcp_channel` | `test_mcp_server.py` | [L177–L186](test_mcp_server.py#L177-L186) |
| `test_http_errors_become_generic_codes` | `test_mcp_server.py` | [L188–L197](test_mcp_server.py#L188-L197) |
| `test_network_failures` | `test_mcp_server.py` | [L199–L210](test_mcp_server.py#L199-L210) |
| `test_unexpected_responses` | `test_mcp_server.py` | [L212–L216](test_mcp_server.py#L212-L216) |
| `test_health` | `test_mcp_server.py` | [L218–L223](test_mcp_server.py#L218-L223) |
| `test_estado_mcp` | `test_mcp_server.py` | [L244–L250](test_mcp_server.py#L244-L250) |
| `test_estado_erp` | `test_mcp_server.py` | [L252–L255](test_mcp_server.py#L252-L255) |
| `test_consultar_erp` | `test_mcp_server.py` | [L257–L265](test_mcp_server.py#L257-L265) |
| `test_invalid_questions_never_reach_fastapi` | `test_mcp_server.py` | [L274–L278](test_mcp_server.py#L274-L278) |
| `test_backend_errors_are_generic` | `test_mcp_server.py` | [L280–L286](test_mcp_server.py#L280-L286) |
| `test_diagnostics_show_names_and_booleans_only` | `test_mcp_server.py` | [L288–L300](test_mcp_server.py#L288-L300) |
| `test_without_configuration` | `test_mcp_server.py` | [L302–L309](test_mcp_server.py#L302-L309) |
| `test_audit_log_has_no_question_or_secrets` | `test_mcp_server.py` | [L311–L318](test_mcp_server.py#L311-L318) |
| `test_window_slides` | `test_mcp_server.py` | [L330–L341](test_mcp_server.py#L330-L341) |
| `test_one_query_at_a_time` | `test_mcp_server.py` | [L343–L350](test_mcp_server.py#L343-L350) |

</details>
