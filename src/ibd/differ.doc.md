# `differ.py`

Core diff engine. Parses source code into ASTs and compares them structurally.

## Architecture
1. `_parse_python_builtin` — uses `ast.parse` (stdlib)
2. `_extract_functions_python` / `_extract_classes_python` / `_extract_imports_python` — walk AST
3. `_diff_dicts` — generic dict diff emitting `SemanticChange`
4. `_find_renames` — heuristic rename detection by matching signatures

## Extending
Add new extractors for Go/TypeScript by wiring tree-sitter parsers into `_get_parser_for_file`.

## Known Limitations
- MVP only supports Python via built-in `ast`
- Tree-sitter fallback exists but is not fully wired to avoid extra deps
- Rename heuristic is line-number + signature based; may miss complex moves
