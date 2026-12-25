"""Checks a file against its format in contracts/."""

import json
import os
from pathlib import Path

from jsonschema import Draft202012Validator

# In the container the folder is mounted. Without it, we find it in the repo.
FOLDER = Path(os.environ.get("PARALLEX_CONTRACTS") or Path(__file__).parents[3] / "contracts")


def read_checked(file: Path, name: str) -> dict:
    schema = json.loads((FOLDER / f"{name}.schema.json").read_text(encoding="utf-8"))
    Draft202012Validator.check_schema(schema)
    content = json.loads(file.read_text(encoding="utf-8"))
    Draft202012Validator(schema).validate(content)
    return content
