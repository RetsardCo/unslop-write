## Overview

`audit.py` delivers a seamless workflow for scanning markdown documentation locally before commits, processing typical files in 18 ms without external network calls.

- **Local Execution:** Runs offline on standard Python without external packages.
- **Threshold Enforcement:** Fails CI builds via `--max 5` when a draft crosses the slop limit.
- **Consistent Reporting:** Prints line numbers and rule identifiers for every flagged span.

Teams can invoke `python audit.py README.md --max 5` inside pre-commit hooks or automated pull-request checks to keep repository documentation direct and readable.
