# SPDX-License-Identifier: MIT
"""Typer CLI for IBD — Intent-Based Diffing.

Docs: cli.doc.md
"""

import json
import sys
from pathlib import Path
from typing import Optional

import typer

from ibd.differ import diff_files, diff_strings

app = typer.Typer(help="IBD — Intent-Based Diffing: semantic code diff")


@app.callback()
def main_callback() -> None:
    """IBD — Intent-Based Diffing."""
    pass


@app.command()
def diff(
    target: str = typer.Argument(..., help="File or directory to diff"),
    intent: Optional[str] = typer.Option(None, "--intent", "-i", help="Intent label for the diff"),
    from_commit: Optional[str] = typer.Option(None, "--from", "-f", help="Git commit (old)"),
    to_commit: Optional[str] = typer.Option(None, "--to", "-t", help="Git commit (new)"),
    before: Optional[str] = typer.Option(None, "--before", "-b", help="Path to before file (for direct comparison)"),
    after: Optional[str] = typer.Option(None, "--after", "-a", help="Path to after file (for direct comparison)"),
    output: Optional[str] = typer.Option(None, "--output", "-o", help="Output JSON file"),
) -> None:
    """Run semantic diff on code files.

    Compares two versions of source code using AST parsing and reports
    structural changes (function add/remove, parameter changes, renames, etc.).
    """
    target_path = Path(target)

    # If --before and --after are provided, do a direct file diff
    if before and after:
        before_path = Path(before)
        after_path = Path(after)
        if not before_path.exists():
            typer.echo(f"Error: before file not found: {before_path}", err=True)
            raise typer.Exit(1)
        if not after_path.exists():
            typer.echo(f"Error: after file not found: {after_path}", err=True)
            raise typer.Exit(1)
        result = diff_files(str(before_path), str(after_path), intent=intent)
    elif target_path.is_file():
        # Single file: need before/after or git commits
        if from_commit and to_commit:
            # Git-based diff would go here; for MVP we read from git show
            import subprocess
            try:
                old = subprocess.check_output(
                    ["git", "show", f"{from_commit}:{target}"],
                    text=True,
                    cwd=target_path.parent if target_path.parent.exists() else "."
                )
                new = subprocess.check_output(
                    ["git", "show", f"{to_commit}:{target}"],
                    text=True,
                    cwd=target_path.parent if target_path.parent.exists() else "."
                )
            except subprocess.CalledProcessError as e:
                typer.echo(f"Git error: {e}", err=True)
                raise typer.Exit(1)
            result = diff_strings(old, new, filename=str(target_path), intent=intent)
        else:
            typer.echo("Error: for single files, provide --before/--after or --from/--to commits", err=True)
            raise typer.Exit(1)
    elif target_path.is_dir():
        typer.echo("Directory diff not yet implemented in MVP", err=True)
        raise typer.Exit(1)
    else:
        typer.echo(f"Error: target not found: {target_path}", err=True)
        raise typer.Exit(1)

    json_out = json.dumps(result, indent=2, ensure_ascii=False)
    if output:
        Path(output).write_text(json_out, encoding="utf-8")
        typer.echo(f"Result written to {output}")
    else:
        typer.echo(json_out)


def main() -> None:
    """Entry point for the ibd CLI."""
    app()


if __name__ == "__main__":
    main()
