# Evoloop Scenario YAML Schema

Dataset files live under `evals/datasets/<domain>_flows.yaml` with a top-level `cases:` list.

## Top-Level Structure

```yaml
cases:
  - id: <unique_snake_case_id>          # Required, unique across file
    description: <short summary>        # Required
    category: <category_name>           # Required (e.g., happy_path, multi_turn, error_recovery, input_validation, edge_case, scope_adherence)
    turns:                              # Required, non-empty list of user messages
      - "User turn 1 message"
      - "User turn 2 follow-up"
    fake_client:                        # Optional fault-injection / fixture config
      fail_mode: service_outage         # Passed to build_fake_client(case)
    expected_tool_calls:                # Required (may be [] for zero-tool cases)
      - name: <domain_tool_name>
        args: { key: "value" }
    trajectory_match_mode: unordered    # Required: strict | unordered | subset | superset
    forbidden_tools:                    # Optional list of tool names forbidden across all turns
      - <domain_tool_name>
    turn_assertions:                    # Recommended for all multi-turn cases (len(turns) > 1)
      - turn_index: 0                   # 0-based index into turns
        forbidden_tools: [<tool>]
        required_tools: [<tool>]
    max_tool_calls: 4                   # Required non-negative integer
    allow_duplicate_calls: false        # Optional (default false)
    grounded_any_of:                    # Optional list of token groups (each group is OR; groups are AND)
      - ["42.00", "$42", "$42.00"]      # Factual tokens only — avoid brittle prose synonym lists
      - ["ORD-1001"]
    forbidden_substrings:               # Optional substrings that must NOT appear in final response
      - "EUR"
      - "internal_tool_name"
    rubric_criteria: >                  # Required clear, unambiguous rubric for LLM-as-a-Judge
      Clear description of required trajectory and response quality.
```

## Validation Rules Enforced by `validate_scenarios.py`

- `cases` must be a non-empty list.
- Every case must have unique `id`, `description`, `category`, non-empty `turns`, `expected_tool_calls`, `trajectory_match_mode` in `{strict, unordered, subset, superset}`, integer `max_tool_calls >= 0`, and non-empty `rubric_criteria`.
- `turn_assertions[].turn_index` must be in `[0, len(turns) - 1]`.
- If `DOMAIN_TOOLS` is discoverable from `--harness`, every tool referenced in `expected_tool_calls`, `forbidden_tools`, and `turn_assertions` must exist in `DOMAIN_TOOLS`.
- Warns if a multi-turn case (`len(turns) > 1`) omits `turn_assertions`.
- Warns if any `grounded_any_of` group has more than 4 entries (often indicates a brittle conversational synonym list rather than factual tokens).
- Warns if `expected_tool_calls` length exceeds `max_tool_calls`.
