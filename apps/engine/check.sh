#!/bin/sh
# Every check of the Engine. The same file runs on your computer and on GitHub.
set -e # Stop at the first problem.
ruff check .          # Mistakes in the code
ruff format --check . # The same style everywhere
pytest                # The tests, including the boundaries
