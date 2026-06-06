# sin-ibd Skill

## Trigger
- User says: "semantic diff", "ast diff", "what changed in this code", "intent based diffing"

## Usage

```bash
ibd diff <file_or_dir> --intent "refactor auth"
ibd diff <file_or_dir> --from <commit> --to <commit>
```

## Output
JSON with semantic change types:
- `function_added` / `function_removed`
- `function_renamed` (old_name, new_name)
- `parameter_changed` (function, old_params, new_params)
- `class_added` / `class_removed` / `class_renamed`
- `import_added` / `import_removed`
- `logic_moved` (heuristic)

## Integration
- Use in CI pipelines to auto-generate changelog entries
- Use in code review to highlight structural changes
- Combine with `sin-orchestrate` for pre-commit checks
