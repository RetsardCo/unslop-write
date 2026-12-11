## Overview

`audit.py` scans markdown files offline in 18 ms median per file and exits non-zero when a document exceeds the configured slop threshold.

Run the check in CI or locally before committing:

```bash
python audit.py README.md --max 5
```

Passing `--max 5` fails the build whenever the draft exceeds that limit, with zero external API calls.
