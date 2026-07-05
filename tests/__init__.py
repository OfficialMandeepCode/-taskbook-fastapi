"""
Module: tests

Purpose:
    Marks the ``tests`` directory as a Python package so pytest and
    absolute imports resolve consistently.

Responsibilities:
    - None beyond package marking.

Usage:
    pytest

Example:
    >>> import tests  # noqa: F401

Dependencies:
    - None.

Notes:
    - Shared fixtures live in ``tests/conftest.py``, auto-discovered by
      pytest; individual test modules should not need to import it
      directly.

Author:
    TODO: Assign author name <author@example.com>
"""
