"""Does the Engine start?"""

import subprocess


def test_the_command_starts_and_says_what_it_is():
    result = subprocess.run(["parallex"], capture_output=True, text=True)

    assert result.returncode == 0
    assert "The Parallex Engine" in result.stdout
