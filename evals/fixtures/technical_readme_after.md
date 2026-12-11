## Overview

`audit.py` scans markdown files offline in 18 ms per file and exits non-zero when a document exceeds the configured slop limit.

Run the check locally or in CI before committing:

```bash
python audit.py README.md --max 5
```

Passing `--max 5` fails the build whenever the document exceeds that limit, printing line numbers and rule identifiers with zero network calls.
