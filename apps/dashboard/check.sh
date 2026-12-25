#!/bin/sh
# Every check of the dashboard. The same file runs on your computer and on GitHub.
set -e         # Stop at the first problem.
npm run style  # Mistakes in the code, and the same style everywhere
npm run types  # TypeScript: does everything fit together?
npm run test   # The tests
