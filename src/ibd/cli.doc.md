# `cli.py`

Typer CLI for IBD. Entry point: `ibd diff ...`.

## Commands
- `diff` — semantic diff between two files or commits

## Flags
- `--intent` / `-i` — human-readable intent label
- `--before` / `-b` — path to before file
- `--after` / `-a` — path to after file
- `--from` / `-f` — old git commit
- `--to` / `-t` — new git commit
- `--output` / `-o` — write JSON result to file

## Exit codes
- `0` — success
- `1` — file not found or git error
