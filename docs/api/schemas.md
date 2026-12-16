# JSON schemas

Every version 1.0.0 document has a `schema_version`, an `object_type`, a
`data` object, and optional JSON `metadata`. Each schema below is a standalone
JSON Schema Draft 2020-12 document. Use the matching schema for each line
of a JSON Lines file. The package includes identical copies in the wheel.

The schemas describe document structure. The Python readers also check
constraints across fields, including acyclicity, parent assignments and domain
membership. See the {doc}`worked examples <../tutorials/json>`.

- {download}`cpnet.schema.json </_static/schemas/v1/cpnet.schema.json>`
- {download}`cpnet_count.schema.json </_static/schemas/v1/cpnet_count.schema.json>`
- {download}`cpt.schema.json </_static/schemas/v1/cpt.schema.json>`
- {download}`dag_count.schema.json </_static/schemas/v1/dag_count.schema.json>`
- {download}`dependency_graph.schema.json </_static/schemas/v1/dependency_graph.schema.json>`
- {download}`dominance_query.schema.json </_static/schemas/v1/dominance_query.schema.json>`
- {download}`dominance_result.schema.json </_static/schemas/v1/dominance_result.schema.json>`
- {download}`generator_config.schema.json </_static/schemas/v1/generator_config.schema.json>`
- {download}`induced_preference_graph.schema.json </_static/schemas/v1/induced_preference_graph.schema.json>`
- {download}`outcome.schema.json </_static/schemas/v1/outcome.schema.json>`
- {download}`outcome_counts.schema.json </_static/schemas/v1/outcome_counts.schema.json>`
- {download}`outcome_stream.schema.json </_static/schemas/v1/outcome_stream.schema.json>`
- {download}`outcomes.schema.json </_static/schemas/v1/outcomes.schema.json>`
- {download}`preference_statement.schema.json </_static/schemas/v1/preference_statement.schema.json>`
