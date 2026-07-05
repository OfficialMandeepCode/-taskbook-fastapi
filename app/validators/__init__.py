"""
Module: app.validators

Purpose:
    Package containing reusable Pydantic validation functions shared
    across multiple schemas, so validation rules (e.g. password
    strength) are defined exactly once.

Responsibilities:
    - Provide plain functions suitable for use as Pydantic v2
      ``AfterValidator``s, applied via ``typing.Annotated``.

Usage:
    from typing import Annotated
    from pydantic import AfterValidator
    from app.validators.common_validators import validate_password_strength

    StrongPassword = Annotated[str, AfterValidator(validate_password_strength)]

Example:
    >>> from app.validators.common_validators import validate_non_blank_string
    >>> validate_non_blank_string("  Work  ")
    'Work'

Dependencies:
    - pydantic v2.

Notes:
    - Validators here must raise ``ValueError`` (not application
      exceptions) so Pydantic converts them into its standard 422
      validation error format automatically.

Author:
    TODO: Assign author name <author@example.com>
"""
