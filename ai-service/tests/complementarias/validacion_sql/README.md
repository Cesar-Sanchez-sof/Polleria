# Complementarias · validacion sql

| Archivo | Funciones | Seleccionadas | Código |
|---|---|---|---|
| `tests/test_validator.py` | 14 | 6 | [ver archivo](https://github.com/Cesar-Sanchez-sof/Polleria/blob/1bd988faa86926c2a990105a43d12ccaf366bad4/ai-service/tests/test_validator.py) |
| `tests/test_registered_entries.py` | 5 | 2 | [ver archivo](https://github.com/Cesar-Sanchez-sof/Polleria/blob/1bd988faa86926c2a990105a43d12ccaf366bad4/ai-service/tests/test_registered_entries.py) |
| `tests/test_allowlist.py` | 9 | 0 | [ver archivo](https://github.com/Cesar-Sanchez-sof/Polleria/blob/1bd988faa86926c2a990105a43d12ccaf366bad4/ai-service/tests/test_allowlist.py) |
| `tests/test_readonly_role.py` | 4 | 0 | [ver archivo](https://github.com/Cesar-Sanchez-sof/Polleria/blob/1bd988faa86926c2a990105a43d12ccaf366bad4/ai-service/tests/test_readonly_role.py) |
| `tests/test_schema_metadata.py` | 6 | 0 | [ver archivo](https://github.com/Cesar-Sanchez-sof/Polleria/blob/1bd988faa86926c2a990105a43d12ccaf366bad4/ai-service/tests/test_schema_metadata.py) |

## `tests/test_validator.py`

| Función | Node ID | Líneas |
|---|---|---|
| `test_valid_cases_are_approved` — seleccionada (grupo [01](../../seleccionadas/)) | `tests/test_validator.py::FixtureCasesTests::test_valid_cases_are_approved` | [L39–L45](https://github.com/Cesar-Sanchez-sof/Polleria/blob/1bd988faa86926c2a990105a43d12ccaf366bad4/ai-service/tests/test_validator.py#L39-L45) |
| `test_invalid_and_adversarial_cases_are_rejected` — seleccionada (grupo [01](../../seleccionadas/)) | `tests/test_validator.py::FixtureCasesTests::test_invalid_and_adversarial_cases_are_rejected` | [L47–L54](https://github.com/Cesar-Sanchez-sof/Polleria/blob/1bd988faa86926c2a990105a43d12ccaf366bad4/ai-service/tests/test_validator.py#L47-L54) |
| `test_no_forbidden_case_is_accepted` — seleccionada (grupo [01](../../seleccionadas/)) | `tests/test_validator.py::FixtureCasesTests::test_no_forbidden_case_is_accepted` | [L56–L60](https://github.com/Cesar-Sanchez-sof/Polleria/blob/1bd988faa86926c2a990105a43d12ccaf366bad4/ai-service/tests/test_validator.py#L56-L60) |
| `test_regenerated_sql_is_single_select_without_writes` | `tests/test_validator.py::ApprovedSqlPropertiesTests::test_regenerated_sql_is_single_select_without_writes` | [L73–L80](https://github.com/Cesar-Sanchez-sof/Polleria/blob/1bd988faa86926c2a990105a43d12ccaf366bad4/ai-service/tests/test_validator.py#L73-L80) |
| `test_regenerated_sql_has_bounded_limit` | `tests/test_validator.py::ApprovedSqlPropertiesTests::test_regenerated_sql_has_bounded_limit` | [L82–L88](https://github.com/Cesar-Sanchez-sof/Polleria/blob/1bd988faa86926c2a990105a43d12ccaf366bad4/ai-service/tests/test_validator.py#L82-L88) |
| `test_regenerated_sql_is_stable` | `tests/test_validator.py::ApprovedSqlPropertiesTests::test_regenerated_sql_is_stable` | [L90–L95](https://github.com/Cesar-Sanchez-sof/Polleria/blob/1bd988faa86926c2a990105a43d12ccaf366bad4/ai-service/tests/test_validator.py#L90-L95) |
| `test_tables_are_within_role_allowlist` — seleccionada (grupo [01](../../seleccionadas/)) | `tests/test_validator.py::ApprovedSqlPropertiesTests::test_tables_are_within_role_allowlist` | [L97–L101](https://github.com/Cesar-Sanchez-sof/Polleria/blob/1bd988faa86926c2a990105a43d12ccaf366bad4/ai-service/tests/test_validator.py#L97-L101) |
| `test_missing_limit_is_added` — seleccionada (grupo [01](../../seleccionadas/)) | `tests/test_validator.py::ApprovedSqlPropertiesTests::test_missing_limit_is_added` | [L103–L105](https://github.com/Cesar-Sanchez-sof/Polleria/blob/1bd988faa86926c2a990105a43d12ccaf366bad4/ai-service/tests/test_validator.py#L103-L105) |
| `test_custom_limits` | `tests/test_validator.py::LimitsTests::test_custom_limits` | [L109–L112](https://github.com/Cesar-Sanchez-sof/Polleria/blob/1bd988faa86926c2a990105a43d12ccaf366bad4/ai-service/tests/test_validator.py#L109-L112) |
| `test_too_long` | `tests/test_validator.py::LimitsTests::test_too_long` | [L114–L117](https://github.com/Cesar-Sanchez-sof/Polleria/blob/1bd988faa86926c2a990105a43d12ccaf366bad4/ai-service/tests/test_validator.py#L114-L117) |
| `test_non_string_input` | `tests/test_validator.py::LimitsTests::test_non_string_input` | [L119–L121](https://github.com/Cesar-Sanchez-sof/Polleria/blob/1bd988faa86926c2a990105a43d12ccaf366bad4/ai-service/tests/test_validator.py#L119-L121) |
| `test_cartesian_joins_are_rejected` — seleccionada (grupo [01](../../seleccionadas/)) | `tests/test_validator.py::CartesianJoinTests::test_cartesian_joins_are_rejected` | [L131–L136](https://github.com/Cesar-Sanchez-sof/Polleria/blob/1bd988faa86926c2a990105a43d12ccaf366bad4/ai-service/tests/test_validator.py#L131-L136) |
| `test_joining_a_single_row_aggregate_is_allowed_but_nothing_else` | `tests/test_validator.py::CartesianJoinTests::test_joining_a_single_row_aggregate_is_allowed_but_nothing_else` | [L138–L150](https://github.com/Cesar-Sanchez-sof/Polleria/blob/1bd988faa86926c2a990105a43d12ccaf366bad4/ai-service/tests/test_validator.py#L138-L150) |
| `test_join_on_columns_is_still_allowed` | `tests/test_validator.py::CartesianJoinTests::test_join_on_columns_is_still_allowed` | [L152–L156](https://github.com/Cesar-Sanchez-sof/Polleria/blob/1bd988faa86926c2a990105a43d12ccaf366bad4/ai-service/tests/test_validator.py#L152-L156) |

## `tests/test_registered_entries.py`

| Función | Node ID | Líneas |
|---|---|---|
| `test_filter_is_added_with_the_alias_chosen_by_the_model` — seleccionada (grupo [01](../../seleccionadas/)) | `tests/test_registered_entries.py::ApplyFilterTests::test_filter_is_added_with_the_alias_chosen_by_the_model` | [L39–L53](https://github.com/Cesar-Sanchez-sof/Polleria/blob/1bd988faa86926c2a990105a43d12ccaf366bad4/ai-service/tests/test_registered_entries.py#L39-L53) |
| `test_or_from_the_model_cannot_bypass_the_filter` — seleccionada (grupo [01](../../seleccionadas/)) | `tests/test_registered_entries.py::ApplyFilterTests::test_or_from_the_model_cannot_bypass_the_filter` | [L55–L58](https://github.com/Cesar-Sanchez-sof/Polleria/blob/1bd988faa86926c2a990105a43d12ccaf366bad4/ai-service/tests/test_registered_entries.py#L55-L58) |
| `test_existing_registered_filter_is_kept_once` | `tests/test_registered_entries.py::ApplyFilterTests::test_existing_registered_filter_is_kept_once` | [L60–L64](https://github.com/Cesar-Sanchez-sof/Polleria/blob/1bd988faa86926c2a990105a43d12ccaf366bad4/ai-service/tests/test_registered_entries.py#L60-L64) |
| `test_unguaranteed_filters_are_rejected` | `tests/test_registered_entries.py::ApplyFilterTests::test_unguaranteed_filters_are_rejected` | [L66–L83](https://github.com/Cesar-Sanchez-sof/Polleria/blob/1bd988faa86926c2a990105a43d12ccaf366bad4/ai-service/tests/test_registered_entries.py#L66-L83) |
| `test_check_detects_missing_or_altered_filter` | `tests/test_registered_entries.py::ApplyFilterTests::test_check_detects_missing_or_altered_filter` | [L85–L90](https://github.com/Cesar-Sanchez-sof/Polleria/blob/1bd988faa86926c2a990105a43d12ccaf366bad4/ai-service/tests/test_registered_entries.py#L85-L90) |

## `tests/test_allowlist.py`

| Función | Node ID | Líneas |
|---|---|---|
| `test_example_loads` | `tests/test_allowlist.py::ExampleAllowlistTests::test_example_loads` | [L24–L28](https://github.com/Cesar-Sanchez-sof/Polleria/blob/1bd988faa86926c2a990105a43d12ccaf366bad4/ai-service/tests/test_allowlist.py#L24-L28) |
| `test_schema_for_role_only_contains_granted_columns` | `tests/test_allowlist.py::ExampleAllowlistTests::test_schema_for_role_only_contains_granted_columns` | [L30–L35](https://github.com/Cesar-Sanchez-sof/Polleria/blob/1bd988faa86926c2a990105a43d12ccaf366bad4/ai-service/tests/test_allowlist.py#L30-L35) |
| `test_allowlist_is_immutable` | `tests/test_allowlist.py::ExampleAllowlistTests::test_allowlist_is_immutable` | [L37–L40](https://github.com/Cesar-Sanchez-sof/Polleria/blob/1bd988faa86926c2a990105a43d12ccaf366bad4/ai-service/tests/test_allowlist.py#L37-L40) |
| `test_always_forbidden_tables` | `tests/test_allowlist.py::RejectedAllowlistTests::test_always_forbidden_tables` | [L48–L51](https://github.com/Cesar-Sanchez-sof/Polleria/blob/1bd988faa86926c2a990105a43d12ccaf366bad4/ai-service/tests/test_allowlist.py#L48-L51) |
| `test_credential_like_columns` | `tests/test_allowlist.py::RejectedAllowlistTests::test_credential_like_columns` | [L53–L58](https://github.com/Cesar-Sanchez-sof/Polleria/blob/1bd988faa86926c2a990105a43d12ccaf366bad4/ai-service/tests/test_allowlist.py#L53-L58) |
| `test_no_wildcards` | `tests/test_allowlist.py::RejectedAllowlistTests::test_no_wildcards` | [L60–L62](https://github.com/Cesar-Sanchez-sof/Polleria/blob/1bd988faa86926c2a990105a43d12ccaf366bad4/ai-service/tests/test_allowlist.py#L60-L62) |
| `test_system_schema` | `tests/test_allowlist.py::RejectedAllowlistTests::test_system_schema` | [L64–L67](https://github.com/Cesar-Sanchez-sof/Polleria/blob/1bd988faa86926c2a990105a43d12ccaf366bad4/ai-service/tests/test_allowlist.py#L64-L67) |
| `test_role_must_reference_declared_objects` | `tests/test_allowlist.py::RejectedAllowlistTests::test_role_must_reference_declared_objects` | [L69–L72](https://github.com/Cesar-Sanchez-sof/Polleria/blob/1bd988faa86926c2a990105a43d12ccaf366bad4/ai-service/tests/test_allowlist.py#L69-L72) |
| `test_unknown_keys_and_types` | `tests/test_allowlist.py::RejectedAllowlistTests::test_unknown_keys_and_types` | [L74–L76](https://github.com/Cesar-Sanchez-sof/Polleria/blob/1bd988faa86926c2a990105a43d12ccaf366bad4/ai-service/tests/test_allowlist.py#L74-L76) |

## `tests/test_readonly_role.py`

| Función | Node ID | Líneas |
|---|---|---|
| `test_role_has_no_dangerous_attributes_and_no_password_in_file` | `tests/test_readonly_role.py::ReadonlyRoleSqlTests::test_role_has_no_dangerous_attributes_and_no_password_in_file` | [L18–L22](https://github.com/Cesar-Sanchez-sof/Polleria/blob/1bd988faa86926c2a990105a43d12ccaf366bad4/ai-service/tests/test_readonly_role.py#L18-L22) |
| `test_only_select_is_ever_granted_and_never_with_grant_option` | `tests/test_readonly_role.py::ReadonlyRoleSqlTests::test_only_select_is_ever_granted_and_never_with_grant_option` | [L24–L30](https://github.com/Cesar-Sanchez-sof/Polleria/blob/1bd988faa86926c2a990105a43d12ccaf366bad4/ai-service/tests/test_readonly_role.py#L24-L30) |
| `test_column_grants_match_the_allowlist_exactly` | `tests/test_readonly_role.py::ReadonlyRoleSqlTests::test_column_grants_match_the_allowlist_exactly` | [L32–L36](https://github.com/Cesar-Sanchez-sof/Polleria/blob/1bd988faa86926c2a990105a43d12ccaf366bad4/ai-service/tests/test_readonly_role.py#L32-L36) |
| `test_session_defaults_force_read_only` | `tests/test_readonly_role.py::ReadonlyRoleSqlTests::test_session_defaults_force_read_only` | [L38–L40](https://github.com/Cesar-Sanchez-sof/Polleria/blob/1bd988faa86926c2a990105a43d12ccaf366bad4/ai-service/tests/test_readonly_role.py#L38-L40) |

## `tests/test_schema_metadata.py`

| Función | Node ID | Líneas |
|---|---|---|
| `test_structure_from_fictitious_schema` | `tests/test_schema_metadata.py::ExtractionTests::test_structure_from_fictitious_schema` | [L50–L67](https://github.com/Cesar-Sanchez-sof/Polleria/blob/1bd988faa86926c2a990105a43d12ccaf366bad4/ai-service/tests/test_schema_metadata.py#L50-L67) |
| `test_no_defaults_comments_or_credentials` | `tests/test_schema_metadata.py::ExtractionTests::test_no_defaults_comments_or_credentials` | [L69–L74](https://github.com/Cesar-Sanchez-sof/Polleria/blob/1bd988faa86926c2a990105a43d12ccaf366bad4/ai-service/tests/test_schema_metadata.py#L69-L74) |
| `test_hash_is_stable_across_line_endings` | `tests/test_schema_metadata.py::ExtractionTests::test_hash_is_stable_across_line_endings` | [L76–L78](https://github.com/Cesar-Sanchez-sof/Polleria/blob/1bd988faa86926c2a990105a43d12ccaf366bad4/ai-service/tests/test_schema_metadata.py#L76-L78) |
| `test_missing_model_is_an_error` | `tests/test_schema_metadata.py::ExtractionTests::test_missing_model_is_an_error` | [L80–L82](https://github.com/Cesar-Sanchez-sof/Polleria/blob/1bd988faa86926c2a990105a43d12ccaf366bad4/ai-service/tests/test_schema_metadata.py#L80-L82) |
| `test_committed_metadata_matches_current_schema` | `tests/test_schema_metadata.py::RepositorySchemaTests::test_committed_metadata_matches_current_schema` | [L88–L95](https://github.com/Cesar-Sanchez-sof/Polleria/blob/1bd988faa86926c2a990105a43d12ccaf366bad4/ai-service/tests/test_schema_metadata.py#L88-L95) |
| `test_only_financial_models_without_sensitive_columns` | `tests/test_schema_metadata.py::RepositorySchemaTests::test_only_financial_models_without_sensitive_columns` | [L97–L111](https://github.com/Cesar-Sanchez-sof/Polleria/blob/1bd988faa86926c2a990105a43d12ccaf366bad4/ai-service/tests/test_schema_metadata.py#L97-L111) |
