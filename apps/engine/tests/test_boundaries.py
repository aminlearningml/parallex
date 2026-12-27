"""Do the parts of the Engine stay apart? The rules are in pyproject.toml.

The first test checks our real code. The others break a copy of it on purpose,
because an alarm that never rings is not a proof that all is well.
"""

import os
import shutil
import subprocess
from pathlib import Path

import pytest

ENGINE = Path(__file__).parent.parent


def check_boundaries(engine: Path) -> subprocess.CompletedProcess:
    return subprocess.run(
        ["lint-imports", "--no-cache"],
        cwd=engine,
        env={**os.environ, "PYTHONPATH": str(engine / "src")},
        capture_output=True,
        text=True,
    )


@pytest.fixture
def copy(tmp_path: Path) -> Path:
    """A copy of the Engine that a test may break."""
    shutil.copy(ENGINE / "pyproject.toml", tmp_path)
    shutil.copytree(ENGINE / "src", tmp_path / "src")
    return tmp_path


def test_our_code_respects_the_boundaries():
    result = check_boundaries(ENGINE)

    assert result.returncode == 0, result.stdout + result.stderr


def test_using_the_front_door_is_allowed(copy: Path):
    (copy / "src/parallex/learning/count.py").write_text("import parallex.corpus\n")

    result = check_boundaries(copy)

    assert result.returncode == 0, result.stdout + result.stderr


@pytest.mark.parametrize(
    "part", ["corpus", "learning", "comparison", "dictionary", "evidence", "films"]
)
def test_reaching_inside_another_part_fails(copy: Path, part: str):
    (copy / f"src/parallex/{part}/secret.py").write_text("")
    (copy / "src/parallex/evals/peek.py").write_text(f"import parallex.{part}.secret\n")

    result = check_boundaries(copy)

    assert result.returncode == 1
    assert f"The inside of {part} is private BROKEN" in result.stdout


@pytest.mark.parametrize("part", ["learning", "comparison", "evidence", "evals"])
def test_a_part_that_counts_or_proves_can_not_use_films(copy: Path, part: str):
    (copy / f"src/parallex/{part}/peek.py").write_text("import parallex.films\n")

    result = check_boundaries(copy)

    assert result.returncode == 1
    assert "Films are only for looking BROKEN" in result.stdout


@pytest.mark.parametrize("part", ["corpus", "learning", "comparison"])
def test_a_part_that_counts_can_not_use_the_dictionary(copy: Path, part: str):
    (copy / f"src/parallex/{part}/peek.py").write_text("import parallex.dictionary\n")

    result = check_boundaries(copy)

    assert result.returncode == 1
    assert "The parts are used in one direction BROKEN" in result.stdout


def test_going_backwards_fails(copy: Path):
    (copy / "src/parallex/corpus/back.py").write_text("import parallex.comparison\n")

    result = check_boundaries(copy)

    assert result.returncode == 1
    assert "The parts are used in one direction BROKEN" in result.stdout
