# 11 · MCP de Modelo R (OAuth, claves demo e identidad)

- **Tipo:** Integración y seguridad (mocks)
- **Objetivo:** Verificar el servidor MCP de Modelo R: herramientas de solo lectura y estrictas, identidad que el cliente no puede suplantar, límites previos a FastAPI, OAuth de WorkOS con metadatos y audiencia exactos, y claves demo independientes y revocables sin reinicio.
- **Reporte HTML:** [11_mcp.html](https://github.com/Cesar-Sanchez-sof/Polleria/blob/1bd988faa86926c2a990105a43d12ccaf366bad4/ai-service/tests/reportes/11_mcp.html)

| Función | Node ID | Código (líneas) | Qué verifica |
|---|---|---|---|
| `test_tools_are_read_only_and_strict` | `tests/test_mcp_server.py::ServerTests::test_tools_are_read_only_and_strict` | [L232–L242](https://github.com/Cesar-Sanchez-sof/Polleria/blob/1bd988faa86926c2a990105a43d12ccaf366bad4/ai-service/tests/test_mcp_server.py#L232-L242) | Las herramientas son de solo lectura y rechazan argumentos no declarados. |
| `test_identity_cannot_be_supplied_by_the_client` | `tests/test_mcp_server.py::ServerTests::test_identity_cannot_be_supplied_by_the_client` | [L267–L272](https://github.com/Cesar-Sanchez-sof/Polleria/blob/1bd988faa86926c2a990105a43d12ccaf366bad4/ai-service/tests/test_mcp_server.py#L267-L272) | El cliente no puede indicar usuario, rol ni módulos. |
| `test_rate_limit_stops_before_fastapi` | `tests/test_mcp_server.py::ServerTests::test_rate_limit_stops_before_fastapi` | [L320–L326](https://github.com/Cesar-Sanchez-sof/Polleria/blob/1bd988faa86926c2a990105a43d12ccaf366bad4/ai-service/tests/test_mcp_server.py#L320-L326) | El límite de consultas actúa antes de llegar a FastAPI. |
| `test_without_token_401_with_resource_metadata` | `tests/test_mcp_auth.py::OAuthHttpFlowTests::test_without_token_401_with_resource_metadata` | [L397–L403](https://github.com/Cesar-Sanchez-sof/Polleria/blob/1bd988faa86926c2a990105a43d12ccaf366bad4/ai-service/tests/test_mcp_auth.py#L397-L403) | Sin token: 401 con los metadatos del recurso OAuth. |
| `test_unmapped_or_spoofing_users_are_denied` | `tests/test_mcp_auth.py::OAuthHttpFlowTests::test_unmapped_or_spoofing_users_are_denied` | [L423–L429](https://github.com/Cesar-Sanchez-sof/Polleria/blob/1bd988faa86926c2a990105a43d12ccaf366bad4/ai-service/tests/test_mcp_auth.py#L423-L429) | Usuarios no mapeados o suplantados se rechazan. |
| `test_audience_and_issuer_must_match_exactly` | `tests/test_mcp_public.py::PublicHttpTests::test_audience_and_issuer_must_match_exactly` | [L256–L269](https://github.com/Cesar-Sanchez-sof/Polleria/blob/1bd988faa86926c2a990105a43d12ccaf366bad4/ai-service/tests/test_mcp_public.py#L256-L269) | La audiencia y el emisor OAuth deben coincidir exactamente. |
| `test_una_clave_no_obtiene_permisos_de_otra` | `tests/test_mcp_claves_demo.py::DemoKeysFlowTests::test_una_clave_no_obtiene_permisos_de_otra` | [L108–L113](https://github.com/Cesar-Sanchez-sof/Polleria/blob/1bd988faa86926c2a990105a43d12ccaf366bad4/ai-service/tests/test_mcp_claves_demo.py#L108-L113) | Una clave demo no obtiene los permisos de otra. |
| `test_desactivar_y_revocar_surten_efecto_sin_reiniciar` | `tests/test_mcp_claves_demo.py::DemoKeysFlowTests::test_desactivar_y_revocar_surten_efecto_sin_reiniciar` | [L115–L119](https://github.com/Cesar-Sanchez-sof/Polleria/blob/1bd988faa86926c2a990105a43d12ccaf366bad4/ai-service/tests/test_mcp_claves_demo.py#L115-L119) | Desactivar y revocar una clave surte efecto sin reiniciar. |

## Ejecutar (PowerShell, desde la raíz del repositorio)
```powershell
cd ai-service; $env:PYTHONPATH='src;.'; .\.venv-mcp\Scripts\python.exe -m pytest tests/test_mcp_server.py::ServerTests::test_tools_are_read_only_and_strict tests/test_mcp_server.py::ServerTests::test_identity_cannot_be_supplied_by_the_client tests/test_mcp_server.py::ServerTests::test_rate_limit_stops_before_fastapi tests/test_mcp_auth.py::OAuthHttpFlowTests::test_without_token_401_with_resource_metadata tests/test_mcp_auth.py::OAuthHttpFlowTests::test_unmapped_or_spoofing_users_are_denied tests/test_mcp_public.py::PublicHttpTests::test_audience_and_issuer_must_match_exactly tests/test_mcp_claves_demo.py::DemoKeysFlowTests::test_una_clave_no_obtiene_permisos_de_otra tests/test_mcp_claves_demo.py::DemoKeysFlowTests::test_desactivar_y_revocar_surten_efecto_sin_reiniciar -v --durations=0
```

Los archivos se conservan completos en `ai-service/tests/` (sin mover ni duplicar): contienen también pruebas complementarias, indexadas en [`../../complementarias/`](../../complementarias/README.md).
