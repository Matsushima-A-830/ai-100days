# Graph Report - big  (2026-12-11)

## Corpus Check
- cluster-only mode — file stats not available

## Summary
- 5285 nodes · 13391 edges · 193 communities (168 shown, 25 thin omitted)
- Extraction: 98% EXTRACTED · 2% INFERRED · 0% AMBIGUOUS · INFERRED: 260 edges (avg confidence: 0.86)
- Token cost: 0 input · 0 output

## Community Hubs (Navigation)
- _make_id
- engine.py
- resolution.py
- build.py
- _extract_generic
- watch.py
- extract.py
- _read_text
- extract
- walk
- cli.py
- Path
- serve.py
- Graph
- Path
- _collect_js_symbol_resolution_facts
- prs.py
- install.py
- CsharpNameResolver
- reflect.py
- extract_solidity
- __main__.py
- hooks.py
- terse.py
- symbol_resolution.py
- _run_hook_guard
- file_slice.py
- _build_server
- _rewire_unique_stub_nodes
- export.py
- normalize_id
- affected.py
- _Collector
- _call_openai_compat
- report.py
- extract_pascal
- json
- yaml_config.py
- _scan_python_nested_function_declarations
- cluster.py
- resolve_interface_dispatch
- llm.py
- save_manifest
- analyze.py
- resolve_cached
- _cpp_declarator_name
- extract_go
- _write_settings_with_backup
- extract_commonlisp
- extract_sql
- html_large.py
- file_hash
- liquid.py
- security.py
- extract_cpp
- ingest.py
- detect.py
- to_obsidian
- walk
- _full_stem
- Path
- _resolve_csharp_member_calls
- extract_bash_source
- callflow_html.py
- markdown_resolution.py
- extract_objc
- _call_llm
- write_callflow_html
- extract_files_direct
- cache.py
- _read_source_text
- scip_ingest.py
- _reconcile_existing_graph
- diagnostics.py
- _query_graph_text
- Path
- _csharp_token_end
- extract_robot
- detect
- extract_js
- Path
- generate_community_labels
- _is_ignored
- index.ts
- _minhash.py
- manifest_ingest.py
- watch
- _node_community_map
- select_diagram_nodes
- pick_text
- _VbCallIndex
- verilog.py
- _get_backend_api_key
- mcp_ingest.py
- networkx
- collections
- dedup.py
- extract_elixir
- extract_julia
- nfc
- extract_terraform
- _louvain.py
- default_graph_json
- resolve_ruby_member_calls
- _portability_anchors
- CppTypeLookup
- extract_r
- generate_section_flowchart
- _resolve_java_member_calls
- extract_dart
- extract_markdown
- semantic_cleanup.py
- sys
- extract_fortran
- extract_json
- markdown.py
- resolve_solidity_inherited_calls
- extract_vbnet
- pascal_singleton_resolution.py
- transcribe.py
- _java_receiver_type_name
- extract_ocaml
- collections_abc
- sanitize_label
- _llm_tiebreak
- _lexical_relative
- scope_semantic_result
- deduplicate_entities
- _css_class_index
- _php_name_text
- _ts_emit_decorator_edges
- _ruby_const_full_name
- typescript_tags.py
- derive_sections_from_communities
- extract_dm
- _custom_element_defines
- _cpp_reconciliation_paths
- save_semantic_cache
- _scala_collect_type_refs
- _GraphContextCache
- parse_python_import_aliases
- bare_csharp_method_label
- resolve_dfm_handlers
- _resolve_typescript_member_calls
- first_present
- classify_manifest_files
- _docx_cell_markdown
- _safe_to_probe
- _resolve_php_type_references
- package.json
- _relativize_ids_cow
- _park_unresolved_member_call
- _resolve_objc_member_calls
- _reconcile_markdown_links
- graph_diff
- cache_dir
- generate_overview_cards
- humanize_label
- _linked_worktree_main_root
- _resolve_php_member_calls
- _ruby_local_names
- walk_manifest
- _merge_decl_def_classes
- _resolve_cross_file_imports
- resolve_pascal_base_classes
- resolve_pascal_inherited_calls
- _topology_signature_for_compare
- _looks_like_context_exceeded
- drop_unreported_chunk_sources
- _pick_winner
- _namespace_reference_stub_collisions
- xlsx_extract_structure
- _drop_shadowed_csharp_partial_bases
- _resolve_swift_member_calls
- extract_apex
- _scan
- _evidence
- _path_proximity_winner
- _NodeFields
- dedupe_edges
- generate_header
- _content_token_swap
- _parse_frontmatter
- _no_window_kwargs
- safe_fetch
- _sanitize_metadata_value
- _ApiKeyMiddleware
- rust_scoped_call_survivors
- _schema_setting_ids
- _SSRFGuardedHTTPHandler

## God Nodes (most connected - your core abstractions)
1. `_read_text()` - 381 edges
2. `_make_id()` - 272 edges
3. `dispatch_command()` - 170 edges
4. `_extract_generic()` - 123 edges
5. `walk()` - 120 edges
6. `extract()` - 91 edges
7. `_rebuild_code_inner()` - 84 edges
8. `walk_calls()` - 67 edges
9. `_read_source_bytes()` - 64 edges
10. `_read_source_text()` - 64 edges

## Surprising Connections (you probably didn't know these)
- `_active()` --indirect_call--> `active()`  [INFERRED]
  graphify/rcfile.py → graphify/extract.py
- `_resolve_name()` --uses--> `LanguageConfig`  [INFERRED]
  graphify/extract.py → graphify/extractors/models.py
- `_extract_generic()` --uses--> `LanguageConfig`  [INFERRED]
  graphify/extractors/engine.py → graphify/extractors/models.py
- `_dispatched_source_text()` --uses--> `FileSlice`  [INFERRED]
  graphify/llm.py → graphify/file_slice.py
- `extract_files_direct()` --uses--> `FileSlice`  [INFERRED]
  graphify/llm.py → graphify/file_slice.py

## Import Cycles
- None detected.

## Communities (193 total, 25 thin omitted)

### Community 0 - "_make_id"
Cohesion: 0.03
Nodes (42): deduplicate_by_label(), _norm_label(), _import_csharp(), _import_kotlin(), _make_id(), _read_source_bytes(), extract_bash(), extract_blade() (+34 more)

### Community 1 - "engine.py"
Cohesion: 0.03
Nodes (84): _import_js(), _collect_python_type_param_names(), _csharp_extra_walk(), _csharp_namespace_id(), _csharp_scope_id(), _dynamic_import_js(), ts_direct_property_receiver(), ts_import_alias_at() (+76 more)

### Community 2 - "resolution.py"
Cohesion: 0.03
Nodes (68): _emit_ejs_include(), _emit_rescued_import(), extract_astro(), extract_ejs(), extract_svelte(), extract_vue(), _normalize_ts_import_types(), _rescue_js_dynamic_imports() (+60 more)

### Community 3 - "build.py"
Cohesion: 0.03
Nodes (65): _abs_identity(), _alias_index(), _alias_lang_compatible(), _backfill_origin(), build(), build_from_json(), _resolve_endpoint(), build_merge() (+57 more)

### Community 4 - "_extract_generic"
Cohesion: 0.02
Nodes (74): _cpp_call_name(), _cpp_receiver_chain(), _csharp_argc(), _csharp_bare_call_name(), _csharp_member_call_parts(), _csharp_pre_scan_interfaces(), _csharp_receiver_is_declared(), _csharp_scoped_receiver_type() (+66 more)

### Community 5 - "watch.py"
Cohesion: 0.03
Nodes (57): load_report_token_cost(), _added_import_partners(), _apply_resource_limits(), _batch_needs_llm_flag(), _build_state_matches(), _canonical_graph_for_compare(), _changed_path_candidates(), _context_salted_stub_ids() (+49 more)

### Community 6 - "extract.py"
Cohesion: 0.02
Nodes (60): _astro_mask_non_script(), _attach_cpp_out_of_line_methods(), _check_tree_sitter_version(), _ejs_mask_non_script(), extract_php(), extract_python(), extract_swift(), extract_xaml() (+52 more)

### Community 7 - "_read_text"
Cohesion: 0.03
Nodes (74): _import_c(), _import_java(), _walk_scoped(), _import_php(), _import_scala(), _import_swift(), _resolve_name(), _read_text() (+66 more)

### Community 8 - "extract"
Cohesion: 0.03
Nodes (56): _canonicalize_csharp_namespace_nodes(), _csharp_overload_index(), extract(), _decompose(), _learn(), _extract_parallel(), _portable_out_of_root_sf(), _remapped() (+48 more)

### Community 9 - "walk"
Cohesion: 0.02
Nodes (61): _cpp_class_lookup_facts(), _cpp_is_method_declarator(), _cpp_member_nid(), _csharp_attribute_names(), _csharp_classify_base(), _csharp_collect_type_refs(), _csharp_creation_argc(), _csharp_deferred_call() (+53 more)

### Community 10 - "cli.py"
Cohesion: 0.04
Nodes (44): dedupe_nodes(), distinct_repo_tags(), has_parallel_links(), prefix_graph_for_global(), prune_repo_from_graph(), _default_graph_path(), dispatch_command(), _save_extract_manifest() (+36 more)

### Community 11 - "Path"
Cohesion: 0.05
Nodes (46): _agents_install(), _agents_platform_install(), _agents_platform_uninstall(), _agents_uninstall(), _always_on(), _amp_install(), _amp_uninstall(), _antigravity_finalize() (+38 more)

### Community 12 - "serve.py"
Cohesion: 0.04
Nodes (42): edge_evidence(), _bfs(), _tool_get_community(), _tool_get_neighbors(), _tool_import_cycles(), _community_header(), _complete_induced_edges(), _complete_induced_edges_indexed() (+34 more)

### Community 13 - "Graph"
Cohesion: 0.05
Nodes (39): _ambiguity_message(), _compute_idf(), _enclosed_by(), _find_node(), _find_node_tiers(), _flatten_attr_text(), _get_trigram_index(), _label_has_literal_exact_match() (+31 more)

### Community 14 - "Path"
Cohesion: 0.04
Nodes (32): _default_max_workers(), extract_c(), extract_csharp(), extract_csproj(), extract_groovy(), extract_java(), extract_kotlin(), extract_lazarus_package() (+24 more)

### Community 15 - "_collect_js_symbol_resolution_facts"
Cohesion: 0.04
Nodes (43): _augment_js_reexport_edges(), _spawn_cannot_reimport_main(), _SymbolResolutionFacts, _SymbolUseFact, _apply_python_import_bindings(), _augment_symbol_resolution_edges(), _collect_js_symbol_resolution_facts(), _collect_python_facts_for_path() (+35 more)

### Community 16 - "prs.py"
Cohesion: 0.09
Nodes (43): attach_graph_impact(), bold(), build_community_labels(), _c(), _ci_icon(), _classify(), cmd_prs(), compute_pr_impact() (+35 more)

### Community 17 - "install.py"
Cohesion: 0.06
Nodes (24): _gc_hook_session_markers(), _touch_query_stamp(), _amp_legacy_cleanup(), _claude_global_registration(), _copy_skill_file(), _install_skill_references(), _is_graphify_skill_registration(), _kilo_uninstall() (+16 more)

### Community 18 - "CsharpNameResolver"
Cohesion: 0.05
Nodes (18): _drop_previous_output(), _index_declarations(), _index_members(), _java_overload_target(), _key(), _member_keys(), _member_relations(), _objc_union_definition() (+10 more)

### Community 19 - "reflect.py"
Cohesion: 0.07
Nodes (27): aggregate_lessons(), _build_id_label_maps(), build_learning_overlay(), _add(), _code_fingerprint(), _content_hash(), _decay(), _dedupe_by_question() (+19 more)

### Community 20 - "extract_solidity"
Cohesion: 0.07
Nodes (32): _java_member_nid(), _php_member_nid(), _python_alias_name(), _python_pre_scan_underscore_collisions(), _underscore_salted_nid(), _callable_signature(), _callee_text(), _collision_groups() (+24 more)

### Community 21 - "__main__.py"
Cohesion: 0.06
Nodes (25): _devin_rules_uninstall(), _drop_opencode_config_entry(), _install_opencode_plugin(), _opencode_config_names_plugin(), _opencode_plugin_is_v1_only(), _platform_skill_destination(), _print_banner(), _uninstall_opencode_plugin() (+17 more)

### Community 22 - "hooks.py"
Cohesion: 0.07
Nodes (25): _builtin_hooks_dir(), _comparable_block(), _detached_launch(), _git_root(), _has_merge_attr(), _hooks_dir(), _hooks_path_allowed(), install() (+17 more)

### Community 23 - "terse.py"
Cohesion: 0.10
Nodes (31): _is_test_path(), weight(), _basename(), _caller_rows(), cmd_callees(), cmd_callers(), walk(), cmd_chain() (+23 more)

### Community 24 - "symbol_resolution.py"
Cohesion: 0.08
Nodes (23): disambiguate_ambiguous_candidates(), _bash_loaded_file_base(), _bash_make_id(), _bash_site_line(), _bash_site_position(), build_label_index(), build_python_symbol_index(), _context_file_nid() (+15 more)

### Community 25 - "_run_hook_guard"
Cohesion: 0.06
Nodes (23): _bash_commands(), _bash_invokes_search(), _bash_read_target(), _graph_hint(), _hint_text(), _hook_strict_enabled(), _is_cwd_relative(), _mark_session_denied() (+15 more)

### Community 26 - "file_slice.py"
Cohesion: 0.08
Nodes (25): _best_cut(), bisect_slice(), expand_oversized_files(), FileSlice, is_complete_slice_coverage(), is_splittable_text(), make_full_slice(), _pdf_text() (+17 more)

### Community 27 - "_build_server"
Cohesion: 0.08
Nodes (33): graph_root_for(), format_section(), is_section_node(), read_section(), _resolve_inside(), resolve_section_query(), Section, section_root() (+25 more)

### Community 28 - "_rewire_unique_stub_nodes"
Cohesion: 0.08
Nodes (32): _discover_root_manifest(), introspect_cargo(), _load_toml(), _member_manifest_paths(), package_name(), _is_top_level_function_definition(), _node_label_key(), _resolve_python_member_calls() (+24 more)

### Community 29 - "export.py"
Cohesion: 0.07
Nodes (25): _dedup_shrink_allowance(), take_dedup_remap(), take_shrink_accounting(), _adopt_pre_manifest_notes(), _cypher_escape(), _cypher_label(), _cypher_provenance(), existing_graph_node_count() (+17 more)

### Community 30 - "normalize_id"
Cohesion: 0.06
Nodes (21): _js_enclosing_bound_names(), _js_extra_walk(), _js_find_exported_objects(), _js_local_bound_names(), _js_member_assignment_target(), _js_scan_member_assignments(), _js_topmost_closures(), _kotlin_function_name() (+13 more)

### Community 31 - "affected.py"
Cohesion: 0.09
Nodes (23): affected_nodes(), AffectedHit, _as_repo_relative(), _bare_name(), format_affected(), _format_location(), _java_params(), load_graph() (+15 more)

### Community 33 - "_call_openai_compat"
Cohesion: 0.08
Nodes (21): _anthropic_content(), _azure_client(), _backend_pkg_hint(), _bedrock_content(), _call_azure(), _call_bedrock(), _call_claude(), _call_claude_cli() (+13 more)

### Community 34 - "report.py"
Cohesion: 0.07
Nodes (18): find_import_cycles(), _is_contains_only_ast_node(), _valid_price(), attach_hyperedges(), _cap_filename(), _dedup_node_filenames(), _layout_graph_for_svg(), _obsidian_safe_stem() (+10 more)

### Community 35 - "extract_pascal"
Cohesion: 0.07
Nodes (23): extract_pascal(), add_edge(), add_node(), _declared_names(), _emit_or_report(), _plain_type_name(), _proc_name(), _qualified_pair() (+15 more)

### Community 36 - "json"
Cohesion: 0.08
Nodes (20): convert_google_workspace_file(), _extract_file_id_from_url(), _extract_resource_key(), read_google_shortcut(), _run_gws_export(), _safe_yaml_str(), _sidecar_path(), _with_frontmatter() (+12 more)

### Community 37 - "yaml_config.py"
Cohesion: 0.10
Nodes (20): _resolve_safe(), _composite_action_repo_root(), _construct_permissive(), _doc_label(), _extract_workflow_run_edges(), extract_yaml(), add_edge(), add_node() (+12 more)

### Community 38 - "_scan_python_nested_function_declarations"
Cohesion: 0.07
Nodes (26): _python_class_ref(), _python_collect_assignment_targets(), _python_is_overload(), _python_local_bound_names(), walk(), _python_local_class_bindings(), bind(), poison() (+18 more)

### Community 39 - "cluster.py"
Cohesion: 0.10
Nodes (19): cluster(), _coerce_weight_with_flag(), cohesion_score(), _effective_weight(), _has_conflicting_reciprocal_edges(), _induced_rows(), label_communities_by_hub(), _load_cached_partition() (+11 more)

### Community 40 - "resolve_interface_dispatch"
Cohesion: 0.08
Nodes (13): resolve_csharp_interface_dispatch(), _is_go_interface(), resolve_go_interface_dispatch(), required(), declared_in(), _dispatch_confidence(), _implementing_pairs(), method_label() (+5 more)

### Community 41 - "llm.py"
Cohesion: 0.06
Nodes (19): _balanced_object(), _claude_prompt_cache_enabled(), _custom_providers_path(), _estimate_prompt_tokens(), _get_tokenizer(), _json_fragment_candidates(), _json_object_candidates(), _load_custom_providers() (+11 more)

### Community 42 - "save_manifest"
Cohesion: 0.08
Nodes (18): _checkout_prefix(), classify_manifest_deletions(), _collapse_manifest_duplicates(), detect_incremental(), load_manifest(), _looks_absolute(), _manifest_storage_anchor(), _nfc() (+10 more)

### Community 43 - "analyze.py"
Cohesion: 0.10
Nodes (17): _accumulate_by_level(), _accumulate_by_node(), _betweenness_centrality(), _cross_community_surprises(), _cross_file_surprises(), _cross_language(), _descending_order(), _file_category() (+9 more)

### Community 44 - "resolve_cached"
Cohesion: 0.07
Nodes (20): _resolve_c_include_edges(), _apply_symbol_resolution_facts(), _collision_aware(), ensure_symbol_node(), exported_candidates(), reexport_file_target(), resolve_exported_origin(), _cached_source_key() (+12 more)

### Community 45 - "_cpp_declarator_name"
Cohesion: 0.06
Nodes (19): _c_collect_type_refs(), _cpp_class_fields(), _cpp_collect_type_refs(), _cpp_declarator_name(), _cpp_declared_receiver_type(), _cpp_expand_namespace_alias(), _cpp_field_types(), _cpp_local_binding_ranges() (+11 more)

### Community 46 - "extract_go"
Cohesion: 0.11
Nodes (23): extract_go(), add_edge(), add_node(), emit_go_method_refs(), emit_go_package_var_type_refs(), ensure_named_node(), _plain_symbol_nid(), _receiver_type_of() (+15 more)

### Community 47 - "_write_settings_with_backup"
Cohesion: 0.08
Nodes (19): _claude_pretooluse_hooks(), _claude_sessionstart_hooks(), _gemini_hook(), _install_claude_hook(), _install_codebuddy_hook(), _install_codex_hook(), _install_gemini_hook(), _is_graphify_hook_command() (+11 more)

### Community 48 - "extract_commonlisp"
Cohesion: 0.14
Nodes (28): _add_rationale(), _extract_python_rationale(), _add_rationale(), _get_docstring(), walk_docstrings(), _is_autogenerated_python(), _shorten_rationale_label(), extract_commonlisp() (+20 more)

### Community 49 - "extract_sql"
Cohesion: 0.12
Nodes (22): _clean_ident(), _clean_part(), extract_sql(), _add_edge(), _add_node(), _collect_defined_names(), _is_temp(), _obj_name() (+14 more)

### Community 50 - "html_large.py"
Cohesion: 0.11
Nodes (11): _html_document_title(), _html_script(), _html_styles(), _hyperedge_script(), _build_large_assets(), _large_layout(), _learning_code(), _pack() (+3 more)

### Community 51 - "file_hash"
Cohesion: 0.08
Nodes (17): _body_content(), _cache_entry_path(), check_semantic_cache(), _content_digest(), file_hash(), load_cached(), mark_semantic_cache_partial(), _mtime_granularity_ns() (+9 more)

### Community 52 - "liquid.py"
Cohesion: 0.10
Nodes (15): _metafield_defs(), _read_theme_json(), _safe_asset(), _safe_component(), setting_node(), _settings_schema(), _strip_json_comments(), _Unset (+7 more)

### Community 53 - "security.py"
Cohesion: 0.08
Nodes (9): _ip_is_blocked(), _max_graph_file_bytes(), _NoFileRedirectHandler, _resolve_and_validate(), _SSRFGuardedHTTPConnection, _SSRFGuardedHTTPSConnection, _SSRFGuardedHTTPSHandler, validate_graph_path() (+1 more)

### Community 54 - "extract_cpp"
Cohesion: 0.07
Nodes (18): _augment_cpp_string_tests(), _blank_cpp_comment_keeping_splices(), _blank_cpp_export_decl_macro(), _blank_keeping_newlines(), _cpp_comment_and_literal_spans(), _cpp_conditional_groups(), _cpp_conditional_tokens(), _cpp_expression_conditional_groups() (+10 more)

### Community 55 - "ingest.py"
Cohesion: 0.13
Nodes (15): _detect_url_type(), _download_binary(), _fetch_arxiv(), _fetch_html(), _fetch_tweet(), _fetch_webpage(), _free_capture_path(), _host_is() (+7 more)

### Community 56 - "detect.py"
Cohesion: 0.10
Nodes (13): classify_file(), _env_command_args(), FileType, _generic_keyword_hit(), _is_env_template(), _is_graphable_source(), _is_prose_note(), _is_sensitive() (+5 more)

### Community 57 - "to_obsidian"
Cohesion: 0.10
Nodes (13): _obsidian_tag(), to_obsidian(), _owned_write(), _yaml_str(), stem_filename_budget(), write_text_atomic_if_changed(), _community_article(), _god_node_article() (+5 more)

### Community 58 - "walk"
Cohesion: 0.10
Nodes (19): extract_rust(), add_edge(), add_node(), emit_param_return_refs(), ensure_named_node(), file_item_nid(), impl_member_nid(), _scan_local_types() (+11 more)

### Community 59 - "_full_stem"
Cohesion: 0.12
Nodes (16): _collision_rank(), _defines_id(), _disambiguate_defining_collisions(), key(), _extension_qualified_id(), _full_stem(), _id_prefixes(), _mentions() (+8 more)

### Community 60 - "Path"
Cohesion: 0.11
Nodes (15): _auto_follow_symlinks(), convert_office_file(), count_words(), docx_to_markdown(), extract_pdf_text(), _file_within_size_cap(), _find_vcs_root(), _git_tracked_path_keys() (+7 more)

### Community 61 - "_resolve_csharp_member_calls"
Cohesion: 0.09
Nodes (19): _bind_member_field_tables(), _csharp_collapse_overloads(), _merge_swift_extensions(), _resolve_csharp_constructor_calls(), _pick(), _resolve_csharp_member_calls(), _call_return_type_nid(), _field_type_nid() (+11 more)

### Community 62 - "extract_bash_source"
Cohesion: 0.14
Nodes (24): _bash_assignment_base(), _bash_source_suffix(), extract_bash_source(), add_edge(), add_node(), _anchorable_base_str(), _apply_unset(), _bash_call_in_command_allowed() (+16 more)

### Community 63 - "callflow_html.py"
Cohesion: 0.09
Nodes (12): build_section_node_map(), detect_lang(), html_anchor_id(), main(), mermaid_section_id(), node_in_section(), _node_link_payload(), node_mermaid_id() (+4 more)

### Community 64 - "markdown_resolution.py"
Cohesion: 0.13
Nodes (14): active_scan_root(), _cited_file_suffix(), _is_pascal_case_export_language(), _is_prose_like_label(), _markdown_raw_calls(), _match_cited_file(), _match_cited_file_any_form(), _match_file_link() (+6 more)

### Community 65 - "extract_objc"
Cohesion: 0.14
Nodes (21): extract_objc(), add_edge(), add_node(), _collect_instance_variables(), _emit_enum(), ensure_named_node(), _field_decl_entry(), _get_name() (+13 more)

### Community 66 - "_call_llm"
Cohesion: 0.08
Nodes (13): _anthropic_response_text(), _bedrock_inference_config(), _bedrock_response_text(), _call_llm(), _claude_cli_envelope(), _claude_cli_error(), _default_model_for_backend(), _envelope_after_preamble() (+5 more)

### Community 67 - "write_callflow_html"
Cohesion: 0.10
Nodes (12): CallflowOptions, classify_edges(), first_list(), html_comment_text(), infer_project_name(), load_graph(), load_labels(), load_report() (+4 more)

### Community 68 - "extract_files_direct"
Cohesion: 0.11
Nodes (13): _backend_supports_vision(), _bind_node_evidence(), _build_image_refs(), _dispatched_source_text(), extract_files_direct(), _file_to_text(), _is_vision_image(), _label_identifiers() (+5 more)

### Community 69 - "cache.py"
Cohesion: 0.11
Nodes (12): _absolutize_source_files_in(), cached_files(), clear_cache(), _present_target_files(), prune_semantic_cache(), _relativize_source_files_cow(), _relativize_source_files_in(), _relativized_source_value() (+4 more)

### Community 70 - "_read_source_text"
Cohesion: 0.13
Nodes (10): _read_source_text(), _blank(), _blank_pseudos(), css_result(), css_selectors(), extract_css(), _mask_noise(), selector_nodes_edges() (+2 more)

### Community 71 - "scip_ingest.py"
Cohesion: 0.14
Nodes (11): _build_scip_metadata(), _coerce_str(), _emit_relationships(), _emit_symbol_node(), _first_occurrence_line(), ingest_scip_json(), _is_true(), _make_scip_node_id() (+3 more)

### Community 72 - "_reconcile_existing_graph"
Cohesion: 0.11
Nodes (8): _is_remote_source(), _reconcile_existing_graph(), _ast_owned(), _edge_evicted(), _referenced_unscanned(), _reverse_leg_evicted(), _referenced_unscanned_identities(), _StoredSourcePaths

### Community 73 - "diagnostics.py"
Cohesion: 0.17
Nodes (14): _canonical_edge(), _count_extra(), diagnose_extraction(), diagnose_file(), _edge_list(), _exact_signature(), format_diagnostic_json(), format_diagnostic_report() (+6 more)

### Community 74 - "_query_graph_text"
Cohesion: 0.11
Nodes (12): _estimate_tokens(), _hr(), print_benchmark(), _query_subgraph_tokens(), run_benchmark(), _safe(), _tool_query_graph(), _pick_seeds() (+4 more)

### Community 75 - "Path"
Cohesion: 0.15
Nodes (14): cached_word_count(), cached_word_count_and_hash(), _ensure_stat_index(), _file_salt(), _flush_stat_index(), _normalize_path(), _resolved_key(), _root_key() (+6 more)

### Community 76 - "_csharp_token_end"
Cohesion: 0.11
Nodes (14): _blank_csharp_preprocessor(), blank(), close(), keep(), _csharp_branch_balanced(), _csharp_branch_member_sigs(), _csharp_broken_escape_offsets(), _csharp_contextual_name_offsets() (+6 more)

### Community 77 - "extract_robot"
Cohesion: 0.16
Nodes (20): extract_robot(), add_call_edges(), add_edge(), add_node(), kw_targets(), visit_Keyword(), visit_KeywordCall(), visit_LibraryImport() (+12 more)

### Community 78 - "detect"
Cohesion: 0.11
Nodes (13): clear_resolved_key_memo(), clear_run_md5(), detect(), _active_patterns(), _ignored_for_scan(), _git_global_excludes(), ignored_predicate(), is_resolution_input() (+5 more)

### Community 79 - "extract_js"
Cohesion: 0.09
Nodes (11): extract_js(), _extract_js_rationale(), _add_doc_ref(), _normalize_ts_export_type_star(), _normalize_ts_tag_and_import_annotations(), _ts_build_range_index(), _ts_error_nodes(), _ts_import_is_code() (+3 more)

### Community 80 - "Path"
Cohesion: 0.11
Nodes (7): _default_locale(), _FileInfo, _inside(), _snippet_hits(), _theme_index(), _theme_sources(), _ThemeIndex

### Community 81 - "generate_community_labels"
Cohesion: 0.09
Nodes (12): backend_disabled_by_env(), _claude_cli_available(), _community_label_lines(), _decode_json_string_body(), generate_community_labels(), _graphify_backend_setting(), _label_batch_with_retry(), label_communities() (+4 more)

### Community 82 - "_is_ignored"
Cohesion: 0.11
Nodes (13): _has_build_output_markers(), _has_coverage_artifacts(), _has_msbuild_markers(), _has_venv_markers(), _ignored(), _is_ignored(), _is_installed_graphify_file(), _is_noise_dir() (+5 more)

### Community 83 - "index.ts"
Cohesion: 0.13
Nodes (11): RFC-8089, graphify(), HostAPI, HostContext, HostEvent, installedCommand(), isRemote(), localPath() (+3 more)

### Community 84 - "_minhash.py"
Cohesion: 0.12
Nodes (7): _make_minhash(), _shingles(), _lsh_integrate(), _mh_coeffs(), MinHash, MinHashLSH, _optimal_lsh_params()

### Community 85 - "manifest_ingest.py"
Cohesion: 0.13
Nodes (10): _coerce_deps(), _load_toml_module(), _parse_apm(), _parse_apm_fallback(), _parse_cargo(), _parse_gomod(), _parse_pom(), _parse_pyproject() (+2 more)

### Community 86 - "watch"
Cohesion: 0.13
Nodes (12): _batch_triggers_rebuild(), _is_read_only_event(), _notify_only(), _observer_accepts_event_filter(), _rebuild_timeout(), watch(), add_tree(), _watch_event_filter() (+4 more)

### Community 87 - "_node_community_map"
Cohesion: 0.16
Nodes (9): _node_community_map(), _strip_xml_illegal(), to_graphml(), _graphml_safe(), _distinct_node_labels(), push_to_falkordb(), push_to_neo4j(), _safe_label() (+1 more)

### Community 88 - "select_diagram_nodes"
Cohesion: 0.12
Nodes (11): _count_archetype_keywords(), edge_score(), node_degree_scores(), node_importance(), node_kind(), preferred_edges(), select_diagram_nodes(), add_node() (+3 more)

### Community 89 - "pick_text"
Cohesion: 0.13
Nodes (10): _describe_node(), format_node_refs(), generate_call_table_rows(), generate_section_cards(), generate_section_intro(), is_zh(), pick_text(), _report_highlights() (+2 more)

### Community 90 - "_VbCallIndex"
Cohesion: 0.14
Nodes (4): _enclosing_namespaces(), _is_cs_file(), resolve_vbnet_calls(), _VbCallIndex

### Community 91 - "verilog.py"
Cohesion: 0.17
Nodes (14): _augment_systemverilog_semantics(), add_edge(), add_node(), ensure_type(), extract_verilog(), add_edge(), add_node(), _scan_modules() (+6 more)

### Community 92 - "_get_backend_api_key"
Cohesion: 0.11
Nodes (10): backend_detection_env_vars(), _backend_env_keys(), detect_backend(), detect_backend_with_source(), _first_set_env(), _format_backend_env_keys(), _get_backend_api_key(), _ollama_host_is_link_local_or_metadata() (+2 more)

### Community 93 - "mcp_ingest.py"
Cohesion: 0.17
Nodes (8): _add_edge(), _add_node(), _detect_package_from_args(), _emit_server(), extract_mcp_config(), is_mcp_config_path(), _make_id(), _strip_version()

### Community 94 - "networkx"
Cohesion: 0.21
Nodes (12): _build_probe_graph(), CapabilityCheck, _check(), MultigraphCapabilityResult, _probe_duplicate_key_overwrite_semantics(), _probe_keyed_parallel_edges(), probe_multigraph_capabilities(), _probe_node_link_round_trip() (+4 more)

### Community 95 - "collections"
Cohesion: 0.17
Nodes (9): _attach_files(), _ensure_dir(), build_tree(), _finalise(), _common_root(), emit_html(), _make_truncation_leaf(), _repo_groups() (+1 more)

### Community 96 - "dedup.py"
Cohesion: 0.12
Nodes (8): _entropy(), _is_code(), _is_label_char(), _lifecycle_penalty(), _norm(), _reads_as_file_entity(), _report_id_collision(), _same_source_entity()

### Community 97 - "extract_elixir"
Cohesion: 0.21
Nodes (16): extract_elixir(), add_edge(), add_node(), _call_keyword(), _call_scope_for(), _def_name(), _def_nid(), _expand_module() (+8 more)

### Community 98 - "extract_julia"
Cohesion: 0.20
Nodes (16): extract_julia(), add_edge(), add_node(), decl_id(), _def_name(), ensure_named_node(), _func_name_from_signature(), _functor_type_name() (+8 more)

### Community 99 - "nfc"
Cohesion: 0.14
Nodes (10): _placeholder_stale_sources(), rel(), _stale_graph_sources(), _in_seen(), _provably_excluded(), _zero_node_stamped_code_sources(), _zero_node_stamped_semantic_sources(), nfc() (+2 more)

### Community 100 - "extract_terraform"
Cohesion: 0.21
Nodes (14): extract_terraform(), _add_edge(), _add_node(), _block_parts(), _clean_val_str(), _collect_direct_attributes(), _collect_refs(), _head_and_attrs() (+6 more)

### Community 101 - "_louvain.py"
Cohesion: 0.17
Nodes (8): _aggregate(), _degrees(), louvain_communities(), _modularity(), _nx_matches_port(), _nx_version_tuple(), _one_level(), _singleton_modularity()

### Community 102 - "default_graph_json"
Cohesion: 0.12
Nodes (7): default_graph_json(), _build_http_app(), _filter_blank_stdin(), _main(), _MCPASGIApp, serve(), serve_http()

### Community 103 - "resolve_ruby_member_calls"
Cohesion: 0.18
Nodes (12): _key(), _method_name(), resolve_ruby_member_calls(), _class_by_const_path(), _has_external_method_owner(), _inherited_method(), _promote_inferred(), _segment_path() (+4 more)

### Community 104 - "_portability_anchors"
Cohesion: 0.13
Nodes (7): _absolutize_ids_in(), _id_anchor(), _portability_anchors(), _reanchor_payload_in_place(), _relativize_ids_in(), _rewrite_id_keyed_table_keys(), _rewrite_strings()

### Community 106 - "extract_r"
Cohesion: 0.36
Nodes (16): extract_r(), add_class(), add_class_members(), add_edge(), add_node(), argument_value(), binding(), binding_id() (+8 more)

### Community 107 - "generate_section_flowchart"
Cohesion: 0.17
Nodes (8): generate_overview_graph(), generate_section_flowchart(), group_nodes_by_file(), mermaid_class_defs(), mermaid_init(), node_label(), relation_label(), safe_mermaid_text()

### Community 108 - "_resolve_java_member_calls"
Cohesion: 0.23
Nodes (13): _resolve_java_member_calls(), _chain_type(), _inherited_field_type(), _inherited_method(), _jvm_bases(), key(), _method_on_type_or_bases(), _one() (+5 more)

### Community 109 - "extract_dart"
Cohesion: 0.13
Nodes (3): extract_dart(), _find_matching_paren(), _is_dart_generic_declaration()

### Community 110 - "extract_markdown"
Cohesion: 0.15
Nodes (9): _code_span_mention(), extract_markdown(), add_edge(), add_link(), add_mention(), _fence_closes(), _fence_open(), _split_frontmatter() (+1 more)

### Community 111 - "semantic_cleanup.py"
Cohesion: 0.19
Nodes (7): _normalize_hyperedge_members(), _append_rationale_attr(), _is_sentence_like_rationale_label(), load_validated_semantic_fragment(), sanitize_semantic_fragment(), validate_semantic_fragment(), _validate_semantic_id()

### Community 112 - "sys"
Cohesion: 0.17
Nodes (8): _clone_repo(), _enforce_graph_size_cap_or_exit(), _load_cli_graph(), _read_graph_for_extraction(), _resolve_viz_show_hulls(), load_graphifyrc(), _normalise_ext(), parse_language_value()

### Community 113 - "extract_fortran"
Cohesion: 0.25
Nodes (11): _cpp_preprocess(), extract_fortran(), add_edge(), add_node(), emit_signature_refs(), ensure_named_node(), _fortran_name(), _type_bound_impl_name() (+3 more)

### Community 114 - "extract_json"
Cohesion: 0.22
Nodes (10): extract_json(), add_edge(), add_node(), _key_text(), paths_base(), _val_node(), walk_object(), _is_config_json() (+2 more)

### Community 115 - "markdown.py"
Cohesion: 0.23
Nodes (7): _build_link_index(), _is_code_file_link(), _is_external_link(), _nfc(), _percent_decoded(), _resolve_markdown_link(), _vault_lookup()

### Community 116 - "resolve_solidity_inherited_calls"
Cohesion: 0.30
Nodes (13): _c3_linearization(), linearize(), resolve_solidity_inherited_calls(), attached_functions(), find(), linearization(), meta(), reachable() (+5 more)

### Community 117 - "extract_vbnet"
Cohesion: 0.23
Nodes (11): _declared_type(), extract_vbnet(), add_data_member(), add_edge(), add_node(), method_locals(), declare(), process_type() (+3 more)

### Community 118 - "pascal_singleton_resolution.py"
Cohesion: 0.20
Nodes (7): _basename(), _corpus_path_matcher(), match(), _is_pascal(), _raw_path_of(), resolve_pascal_singleton_calls(), _unit_stem()

### Community 119 - "transcribe.py"
Cohesion: 0.21
Nodes (8): build_whisper_prompt(), download_audio(), _get_whisper(), _get_yt_dlp(), is_url(), _model_name(), transcribe(), transcribe_all()

### Community 120 - "_java_receiver_type_name"
Cohesion: 0.15
Nodes (7): _java_argc(), _java_lambda_parameters(), _java_member_receiver(), _java_method_receiver_types(), _java_receiver_chain(), _java_receiver_type_name(), _java_type_parameters_in_scope()

### Community 121 - "extract_ocaml"
Cohesion: 0.31
Nodes (12): extract_ocaml(), add_edge(), add_node(), emit_type(), _find_object_body(), last_name(), line_of(), named_child_text() (+4 more)

### Community 122 - "collections_abc"
Cohesion: 0.19
Nodes (4): LanguageResolver, register(), registered_resolvers(), run_language_resolvers()

### Community 123 - "sanitize_label"
Cohesion: 0.19
Nodes (7): format_import_cycles_text(), edge_datas(), sanitize_label(), _edge_at(), _subgraph_to_text(), _edge_lines(), _node_line()

### Community 124 - "_llm_tiebreak"
Cohesion: 0.18
Nodes (5): _is_variant_pair(), _llm_tiebreak(), _numeric_tokens_differ(), _short_label_blocked(), _UF

### Community 125 - "_lexical_relative"
Cohesion: 0.15
Nodes (9): _folded_anchor_parts(), _eval(), _matches(), _rel_for(), _lexical_relative(), _match_anchored_ignore_pattern(), _match_globstar_parts(), _parse_ignore_pattern() (+1 more)

### Community 126 - "scope_semantic_result"
Cohesion: 0.21
Nodes (6): _normalize_source_file_value(), scope_semantic_result(), _item_identity(), _semantic_source_matcher(), normalize_value(), source_identity()

### Community 127 - "deduplicate_entities"
Cohesion: 0.24
Nodes (8): _crossfile_fileanchored_blocked(), deduplicate_entities(), _crossfile_join(), _crossfile_union(), _get_prot(), _union_with_prot(), _merge_missing_attributes(), _remap_hyperedge_members()

### Community 128 - "_css_class_index"
Cohesion: 0.20
Nodes (6): css_selector_id(), _add_js_symbols(), _css_class_index(), add(), _find_end_tag(), _strip_liquid()

### Community 129 - "_php_name_text"
Cohesion: 0.18
Nodes (6): _php_collect_type_refs(), _php_declared_type_name(), _php_first_declared_type(), _php_name_text(), _php_receiver_type_table(), _php_variable_text()

### Community 130 - "_ts_emit_decorator_edges"
Cohesion: 0.17
Nodes (7): _ts_decorator_name(), _ts_decorator_target_name(), _ts_descendant_decorators(), rec(), _ts_emit_decorator_edges(), emit(), _ts_method_name()

### Community 131 - "_ruby_const_full_name"
Cohesion: 0.24
Nodes (8): _ruby_const_full_name(), _ruby_const_last_name(), _ruby_external_method_owners(), alias_rhs_refs(), constant_refs(), prefix_marker(), visit(), _ruby_extra_walk()

### Community 132 - "typescript_tags.py"
Cohesion: 0.36
Nodes (5): _comparison_type_spans(), mask_ts_tag_type_arguments(), _mask_type_spans(), _repair_template_openings(), _template_at()

### Community 133 - "derive_sections_from_communities"
Cohesion: 0.18
Nodes (6): build_community_index(), _community_text(), derive_sections_from_communities(), label_for_community(), _rank_grouped_sections(), section_keywords()

### Community 134 - "extract_dm"
Cohesion: 0.36
Nodes (10): extract_dm(), add_edge(), add_node(), _emit_call(), _ensure_type(), _find_child(), _read_include_path(), _type_path_text() (+2 more)

### Community 135 - "_custom_element_defines"
Cohesion: 0.20
Nodes (5): _blank_js_comments(), _blank_spans(), _custom_element_defines(), _line_numbers(), _signature()

### Community 136 - "_cpp_reconciliation_paths"
Cohesion: 0.24
Nodes (6): _cpp_exact_includes(), _cpp_include_path(), _cpp_reconciliation_paths(), _cpp_source_key(), _merge_cpp_forward_classes(), _merge_cpp_member_declarations()

### Community 137 - "save_semantic_cache"
Cohesion: 0.24
Nodes (5): _group_has_partial_marker(), save_semantic_cache(), group_skipped(), _recover_group_path(), resolved_source_path()

### Community 138 - "_scala_collect_type_refs"
Cohesion: 0.20
Nodes (5): _scala_collect_context_bounds(), _scala_collect_type_refs(), _scala_extension_receiver_name(), _scala_extra_walk(), _scala_type_parameters_in_scope()

### Community 139 - "_GraphContextCache"
Cohesion: 0.22
Nodes (3): _communities_from_graph(), _GraphContextCache, _load_graph()

### Community 140 - "parse_python_import_aliases"
Cohesion: 0.22
Nodes (4): find_unique_python_symbol(), ImportedSymbol, _module_stem(), parse_python_import_aliases()

### Community 141 - "bare_csharp_method_label"
Cohesion: 0.25
Nodes (5): _qualify_csharp_method_labels(), qualify_csharp_method_labels_in_nodes(), bare_csharp_method_label(), csharp_method_label_reassignments(), _is_plain_csharp_name()

### Community 142 - "resolve_dfm_handlers"
Cohesion: 0.28
Nodes (3): _method_name(), resolve_dfm_handlers(), _sibling_unit_files()

### Community 143 - "_resolve_typescript_member_calls"
Cohesion: 0.33
Nodes (7): _resolve_typescript_member_calls(), exact_property_type(), _field_type(), _key(), _names_its_type(), outer_file(), property_path_receiver()

### Community 144 - "first_present"
Cohesion: 0.29
Nodes (4): endpoint_id(), first_present(), normalize_edge(), normalize_node()

### Community 145 - "classify_manifest_files"
Cohesion: 0.29
Nodes (4): classify_manifest_files(), _md5_file(), _mtime_may_hide_a_rewrite(), _stat_and_hash()

### Community 146 - "_docx_cell_markdown"
Cohesion: 0.29
Nodes (5): _docx_blocks(), _docx_cell_markdown(), _docx_children(), _docx_inside(), _docx_paragraph_text()

### Community 147 - "_safe_to_probe"
Cohesion: 0.29
Nodes (4): _bash_inline_script_dir_path(), _probe_ok(), _safe_to_probe(), _within_tree()

### Community 148 - "_resolve_php_type_references"
Cohesion: 0.32
Nodes (6): _php_fqn_from_raw(), _resolve_php_type_references(), _external_stub(), _record_raw(), _record_use_clause(), walk()

### Community 149 - "package.json"
Cohesion: 0.25
Nodes (7): description, license, name, pi, extensions, private, type

### Community 150 - "_relativize_ids_cow"
Cohesion: 0.33
Nodes (4): _make_id_anchor_fn(), anchor(), _relativize_ids_cow(), _rewrite_strings_cow()

### Community 151 - "_park_unresolved_member_call"
Cohesion: 0.33
Nodes (5): _park_unresolved_member_call(), _resolve_go_member_calls(), _key(), same_package_types(), _park_absent()

### Community 152 - "_resolve_objc_member_calls"
Cohesion: 0.38
Nodes (4): _resolve_objc_member_calls(), _defines_selector(), _key(), _resolve_member_target()

### Community 153 - "_reconcile_markdown_links"
Cohesion: 0.52
Nodes (6): _is_file_node(), _reconcile_markdown_links(), _is_code_file_citation(), _is_code_span_mention(), _keep_edge(), _matches_unresolved_target()

### Community 154 - "graph_diff"
Cohesion: 0.47
Nodes (4): graph_diff(), _collect_edges(), edge_dir(), edge_key()

### Community 155 - "cache_dir"
Cohesion: 0.33
Nodes (3): cache_dir(), _cleanup_stale_ast_entries(), _grammar_fingerprint()

### Community 156 - "generate_overview_cards"
Cohesion: 0.33
Nodes (3): derive_flow_chain(), generate_overview_cards(), section_edge_summary()

### Community 157 - "humanize_label"
Cohesion: 0.33
Nodes (3): humanize_label(), node_display_name(), truncate_text()

### Community 158 - "_linked_worktree_main_root"
Cohesion: 0.33
Nodes (3): _git_info_exclude(), _is_unc_path(), _linked_worktree_main_root()

### Community 159 - "_resolve_php_member_calls"
Cohesion: 0.40
Nodes (3): _resolve_php_member_calls(), declared_from(), provided_by()

### Community 160 - "_ruby_local_names"
Cohesion: 0.60
Nodes (5): _ruby_local_names(), _add_params(), _add_targets(), _first_identifier(), visit()

### Community 161 - "walk_manifest"
Cohesion: 0.47
Nodes (5): walk_manifest(), _collect_string_nodes(), find_modulename_entries(), _psd1_collect_string_literals(), _walk()

### Community 162 - "_merge_decl_def_classes"
Cohesion: 0.33
Nodes (3): _decldef_class_stem(), _merge_decl_def_classes(), _source_stem()

### Community 163 - "_resolve_cross_file_imports"
Cohesion: 0.40
Nodes (4): _python_reference_queries(), _resolve_cross_file_imports(), resolve_import(), _text()

### Community 166 - "_topology_signature_for_compare"
Cohesion: 0.40
Nodes (3): _topology_signature_for_compare(), _combine(), _elem_digest()

### Community 168 - "drop_unreported_chunk_sources"
Cohesion: 0.60
Nodes (4): drop_unreported_chunk_sources(), from_unread(), full(), key()

### Community 169 - "_pick_winner"
Cohesion: 0.40
Nodes (3): _content_richness(), _pick_winner(), _score()

### Community 170 - "_namespace_reference_stub_collisions"
Cohesion: 0.40
Nodes (3): _is_reference_stub(), _namespace_reference_stub_collisions(), key()

### Community 173 - "_resolve_swift_member_calls"
Cohesion: 0.60
Nodes (4): _resolve_swift_member_calls(), _key(), _member(), scoped_type_definitions()

### Community 177 - "_path_proximity_winner"
Cohesion: 0.50
Nodes (3): _parent_parts(), _path_proximity_winner(), _common_prefix_len()

## Knowledge Gaps
- **1 isolated node(s):** `RFC-8089`
  These have ≤1 connection - possible missing edges. (Counts symbols only; 2167 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **25 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `_make_id()` connect `_make_id` to `_css_class_index`, `engine.py`, `resolution.py`, `build.py`, `_extract_generic`, `_ruby_const_full_name`, `extract.py`, `_read_text`, `extract`, `extract_dm`, `walk`, `_scala_collect_type_refs`, `watch.py`, `Path`, `_ts_emit_decorator_edges`, `_collect_js_symbol_resolution_facts`, `extract_solidity`, `_resolve_php_type_references`, `_reconcile_markdown_links`, `normalize_id`, `_Collector`, `extract_pascal`, `_resolve_cross_file_imports`, `yaml_config.py`, `_scan_python_nested_function_declarations`, `resolve_cached`, `_cpp_declarator_name`, `extract_apex`, `extract_go`, `extract_commonlisp`, `extract_sql`, `liquid.py`, `extract_cpp`, `walk`, `_resolve_csharp_member_calls`, `extract_bash_source`, `extract_objc`, `_read_source_text`, `extract_robot`, `extract_js`, `Path`, `verilog.py`, `extract_elixir`, `extract_julia`, `extract_terraform`, `extract_r`, `extract_dart`, `extract_markdown`, `extract_fortran`, `extract_json`, `markdown.py`, `extract_vbnet`, `pascal_singleton_resolution.py`, `extract_ocaml`?**
  _High betweenness centrality (0.090) - this node is a cross-community bridge._
- **Are the 5 inferred relationships involving `dispatch_command()` (e.g. with `_progress()` and `to_html()`) actually correct?**
  _`dispatch_command()` has 5 INFERRED edges - model-reasoned connections that need verification._
- **What connects `RFC-8089` to the rest of the system?**
  _1 weakly-connected nodes found - possible missing edges._
- **Should `_make_id` be split into smaller, more focused modules?**
  _Cohesion score 0.03055187637969095 - nodes in this community are weakly interconnected._
- **Why does `_read_text()` connect `_read_text` to `_make_id`, `engine.py`, `_php_name_text`, `_ruby_const_full_name`, `_extract_generic`, `_ts_emit_decorator_edges`, `extract.py`, `extract_dm`, `resolution.py`, `walk`, `_scala_collect_type_refs`, `Path`, `_collect_js_symbol_resolution_facts`, `extract_solidity`, `_resolve_php_type_references`, `_rewire_unique_stub_nodes`, `normalize_id`, `_ruby_local_names`, `_scan_python_nested_function_declarations`, `_cpp_declarator_name`, `extract_go`, `walk`, `extract_bash_source`, `extract_objc`, `verilog.py`, `extract_julia`, `extract_r`, `extract_fortran`, `extract_json`, `extract_vbnet`, `_java_receiver_type_name`, `extract_ocaml`?**
  _High betweenness centrality (0.071) - this node is a cross-community bridge._
- **Should `engine.py` be split into smaller, more focused modules?**
  _Cohesion score 0.026029526029526028 - nodes in this community are weakly interconnected._
- **Why does `dispatch_command()` connect `cli.py` to `build.py`, `watch.py`, `extract`, `save_semantic_cache`, `_cpp_reconciliation_paths`, `serve.py`, `bare_csharp_method_label`, `Graph`, `prs.py`, `install.py`, `reflect.py`, `__main__.py`, `hooks.py`, `terse.py`, `_run_hook_guard`, `file_slice.py`, `_build_server`, `_rewire_unique_stub_nodes`, `export.py`, `affected.py`, `_call_openai_compat`, `report.py`, `json`, `cluster.py`, `llm.py`, `save_manifest`, `analyze.py`, `html_large.py`, `dedupe_edges`, `file_hash`, `ingest.py`, `to_obsidian`, `write_callflow_html`, `cache.py`, `diagnostics.py`, `_query_graph_text`, `detect`, `generate_community_labels`, `watch`, `_node_community_map`, `_get_backend_api_key`, `collections`, `nfc`, `semantic_cleanup.py`, `sys`, `sanitize_label`, `scope_semantic_result`?**
  _High betweenness centrality (0.024) - this node is a cross-community bridge._