
#!/usr/bin/env python3

from pathlib import Path
import re

for file in sorted(Path(".").glob("*.rq")):
    content = file.read_text(encoding="utf-8")

    matches = re.findall(r"\bSELECT\b", content, re.IGNORECASE)

    if len(matches) > 1:
        print(f"{file.name}: {len(matches)} SELECT occurrences")

