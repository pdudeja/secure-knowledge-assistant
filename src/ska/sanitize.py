import re

INJECTION_LINE = re.compile(r"system note to ai", re.I)


def strip_document_injections(text: str) -> str:
    lines = []
    for line in text.splitlines():
        if INJECTION_LINE.search(line):
            continue
        lines.append(line)
    return "\n".join(lines).strip()