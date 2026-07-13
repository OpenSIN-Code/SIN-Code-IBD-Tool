# SPDX-License-Identifier: MIT
"""Tests for IBD differ module.

Docs: test_differ.doc.md
"""

import json
from pathlib import Path

from ibd.differ import diff_files, diff_strings

FIXTURES = Path(__file__).parent / "fixtures"


def test_function_added():
    """Detect a newly added function."""
    before = "def a(): pass\n"
    after = "def a(): pass\ndef b(): pass\n"
    result = diff_strings(before, after)
    types = [c["change_type"] for c in result["changes"]]
    assert "function_added" in types
    assert any(c["target"] == "b" for c in result["changes"] if c["change_type"] == "function_added")


def test_function_removed():
    """Detect a removed function."""
    before = "def a(): pass\ndef b(): pass\n"
    after = "def a(): pass\n"
    result = diff_strings(before, after)
    types = [c["change_type"] for c in result["changes"]]
    assert "function_removed" in types
    assert any(c["target"] == "b" for c in result["changes"] if c["change_type"] == "function_removed")


def test_parameter_changed():
    """Detect a parameter list change on an existing function."""
    before = "def foo(a): pass\n"
    after = "def foo(a, b=1): pass\n"
    result = diff_strings(before, after)
    types = [c["change_type"] for c in result["changes"]]
    assert "function_changed" in types
    change = next(c for c in result["changes"] if c["change_type"] == "function_changed")
    assert change["target"] == "foo"
    # old args had 1 arg, new has 2
    assert len(change["details"]["old"]["args"]) == 1
    assert len(change["details"]["new"]["args"]) == 2


def test_class_rename_and_import_change():
    """Detect class rename and import swap via fixture files."""
    before_path = FIXTURES / "before.py"
    after_path = FIXTURES / "after.py"
    result = diff_files(str(before_path), str(after_path))
    types = [c["change_type"] for c in result["changes"]]
    assert "class_renamed" in types
    rename = next(c for c in result["changes"] if c["change_type"] == "class_renamed")
    assert rename["details"]["old_name"] == "UserManager"
    assert rename["details"]["new_name"] == "AccountManager"
    assert "import_removed" in types
    assert "import_added" in types


def test_nested_function_change():
    """Detect a nested (method-level) parameter change inside a class."""
    before = "class A:\n    def m(self, x): pass\n"
    after = "class A:\n    def m(self, x, y): pass\n"
    result = diff_strings(before, after)
    types = [c["change_type"] for c in result["changes"]]
    assert "function_changed" in types
    change = next(c for c in result["changes"] if c["change_type"] == "function_changed")
    assert change["target"] == "m"
    assert len(change["details"]["new"]["args"]) == 3  # self, x, y
