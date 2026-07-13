# SPDX-License-Identifier: MIT
"""Core diff logic for IBD — compares two ASTs and reports structural changes.

Uses tree-sitter for Python/Go/TypeScript parsing. Falls back to Python's
built-in `ast` module when tree-sitter is unavailable.

Docs: differ.doc.md
"""

import ast
import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

# Try to import tree-sitter; fall back to pure Python ast on failure.
try:
    from tree_sitter import Language, Parser, Tree
    from tree_sitter_python import language as python_language
    HAS_TREE_SITTER = True
except ImportError:
    HAS_TREE_SITTER = False
    python_language = None  # type: ignore


@dataclass
class SemanticChange:
    """Represents a single semantic change detected between two ASTs."""
    change_type: str  # e.g., "function_added", "parameter_changed"
    target: str       # name of the affected symbol
    details: Dict[str, Any] = field(default_factory=dict)
    intent: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "change_type": self.change_type,
            "target": self.target,
            "details": self.details,
            "intent": self.intent,
        }


# ── AST Helpers ──────────────────────────────────────

def _parse_python_builtin(source: str) -> ast.AST:
    """Parse Python source using the built-in ast module."""
    return ast.parse(source)


def _parse_tree_sitter(source: str, language: Any) -> Any:
    """Parse source using tree-sitter."""
    parser = Parser(language)
    return parser.parse(source.encode("utf-8"))


def _get_parser_for_file(filepath: str) -> Tuple[Any, bool]:
    """Return a parser function and a flag indicating whether it is tree-sitter."""
    suffix = Path(filepath).suffix.lower()
    if suffix == ".py":
        if HAS_TREE_SITTER and python_language is not None:
            return (python_language, True)
        return (_parse_python_builtin, False)
    # MVP: only Python fully supported; other languages fall back to text
    return (None, False)


# ── Python AST extraction (built-in ast) ──────────────────────────────────────

def _extract_functions_python(tree: ast.AST) -> Dict[str, Dict[str, Any]]:
    """Extract function definitions from a Python AST.

    Returns a mapping: func_name → {args: [...], returns: bool, line: int}
    """
    funcs: Dict[str, Dict[str, Any]] = {}
    for node in ast.walk(tree):
        if isinstance(node, ast.FunctionDef):
            args = [arg.arg for arg in node.args.args]
            # Include defaults count for heuristic
            defaults = [ast.unparse(d) if hasattr(ast, "unparse") else "..." for d in node.args.defaults]
            funcs[node.name] = {
                "args": args,
                "defaults": defaults,
                "line": node.lineno,
            }
    return funcs


def _extract_classes_python(tree: ast.AST) -> Dict[str, Dict[str, Any]]:
    """Extract class definitions from a Python AST.

    Returns a mapping: class_name → {bases: [...], line: int}
    """
    classes: Dict[str, Dict[str, Any]] = {}
    for node in ast.walk(tree):
        if isinstance(node, ast.ClassDef):
            bases = [ast.unparse(b) if hasattr(ast, "unparse") else "..." for b in node.bases]
            classes[node.name] = {
                "bases": bases,
                "line": node.lineno,
            }
    return classes


def _extract_imports_python(tree: ast.AST) -> Dict[str, str]:
    """Extract top-level imports from a Python AST.

    Returns a mapping: imported_name → module (or "" for absolute imports).
    """
    imports: Dict[str, str] = {}
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                imports[alias.name] = ""
        elif isinstance(node, ast.ImportFrom):
            module = node.module or ""
            for alias in node.names:
                imports[alias.asname or alias.name] = module
    return imports


# ── Diff Engine ──────────────────────────────────────

def _diff_dicts(
    old: Dict[str, Any],
    new: Dict[str, Any],
    change_type_added: str,
    change_type_removed: str,
    change_type_changed: str,
    identifier_key: str = "line",
) -> List[SemanticChange]:
    """Compare two dicts keyed by name and emit SemanticChange objects."""
    changes: List[SemanticChange] = []
    old_keys = set(old.keys())
    new_keys = set(new.keys())

    for added in new_keys - old_keys:
        changes.append(SemanticChange(change_type=change_type_added, target=added))

    for removed in old_keys - new_keys:
        changes.append(SemanticChange(change_type=change_type_removed, target=removed))

    for common in old_keys & new_keys:
        old_val = old[common]
        new_val = new[common]
        if old_val != new_val:
            changes.append(
                SemanticChange(
                    change_type=change_type_changed,
                    target=common,
                    details={"old": old_val, "new": new_val},
                )
            )

    return changes


def _find_renames(
    old: Dict[str, Any],
    new: Dict[str, Any],
    change_type: str = "function_renamed",
) -> List[SemanticChange]:
    """Heuristic: detect renames by matching signature structure.

    If a function disappeared and a new one appeared with the same args
    (and same line number roughly), treat it as a rename.
    """
    changes: List[SemanticChange] = []
    old_keys = set(old.keys())
    new_keys = set(new.keys())
    removed = old_keys - new_keys
    added = new_keys - old_keys

    for rem in removed:
        for add in added:
            # Simple heuristic: same argument list and same line number
            if old[rem].get("args") == new[add].get("args") and abs(
                old[rem].get("line", 0) - new[add].get("line", 0)
            ) <= 2:
                changes.append(
                    SemanticChange(
                        change_type=change_type,
                        target=add,
                        details={"old_name": rem, "new_name": add},
                    )
                )
    return changes


# ── Public API ──────────────────────────────────────

def diff_strings(
    old_source: str,
    new_source: str,
    filename: str = "<string>",
    intent: Optional[str] = None,
) -> Dict[str, Any]:
    """Compare two source strings and return a semantic diff report.

    Args:
        old_source: The original source code.
        new_source: The modified source code.
        filename: Filename for metadata.
        intent: Optional human-readable intent label.

    Returns:
        JSON-serialisable dict with semantic changes.
    """
    parser_info, is_tree_sitter = _get_parser_for_file(filename)

    # MVP: use Python built-in ast for reliability; tree-sitter can be added later
    if filename.endswith(".py") or not is_tree_sitter:
        old_tree = _parse_python_builtin(old_source)
        new_tree = _parse_python_builtin(new_source)
    else:
        # Fallback: tree-sitter (not fully wired in MVP to keep deps light)
        old_tree = _parse_python_builtin(old_source)
        new_tree = _parse_python_builtin(new_source)

    old_funcs = _extract_functions_python(old_tree)
    new_funcs = _extract_functions_python(new_tree)
    old_classes = _extract_classes_python(old_tree)
    new_classes = _extract_classes_python(new_tree)
    old_imports = _extract_imports_python(old_tree)
    new_imports = _extract_imports_python(new_tree)

    changes: List[SemanticChange] = []

    # Function changes
    changes.extend(_find_renames(old_funcs, new_funcs, "function_renamed"))
    changes.extend(
        _diff_dicts(
            old_funcs, new_funcs,
            "function_added", "function_removed", "function_changed",
        )
    )

    # Class changes
    changes.extend(_find_renames(old_classes, new_classes, "class_renamed"))
    changes.extend(
        _diff_dicts(
            old_classes, new_classes,
            "class_added", "class_removed", "class_changed",
        )
    )

    # Import changes
    changes.extend(
        _diff_dicts(
            old_imports, new_imports,
            "import_added", "import_removed", "import_changed",
        )
    )

    # Attach intent to all changes if provided
    if intent:
        for ch in changes:
            ch.intent = intent

    return {
        "filename": filename,
        "intent": intent,
        "language": "python",
        "changes": [ch.to_dict() for ch in changes],
        "summary": {
            "total": len(changes),
            "added": len([c for c in changes if "added" in c.change_type]),
            "removed": len([c for c in changes if "removed" in c.change_type]),
            "changed": len([c for c in changes if "changed" in c.change_type]),
            "renamed": len([c for c in changes if "renamed" in c.change_type]),
        },
    }


def diff_files(
    old_path: str,
    new_path: str,
    intent: Optional[str] = None,
) -> Dict[str, Any]:
    """Compare two files on disk and return a semantic diff report.

    Args:
        old_path: Path to the original file.
        new_path: Path to the modified file.
        intent: Optional human-readable intent label.

    Returns:
        JSON-serialisable dict with semantic changes.
    """
    old_source = Path(old_path).read_text(encoding="utf-8")
    new_source = Path(new_path).read_text(encoding="utf-8")
    return diff_strings(old_source, new_source, filename=new_path, intent=intent)
