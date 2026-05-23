from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
WIRES_DIR = ROOT / "content" / "wires"

ITEM_TAGS_RE = re.compile(r'^\s+tags:\s*\[(.*?)\]\s*$', re.MULTILINE)
PAGE_TAGS_RE = re.compile(r'^tags:\s*\[.*?\]\s*$', re.MULTILINE)


def split_front_matter(text: str):
    """
    Robustly split Hugo YAML front matter.
    Allows BOM, CRLF, and minor whitespace around delimiter lines.
    """
    text = text.lstrip("\ufeff")
    lines = text.splitlines(keepends=True)

    if not lines or lines[0].strip() != "---":
        return None, None

    for i in range(1, len(lines)):
        if lines[i].strip() == "---":
            front_matter = "".join(lines[1:i])
            rest = "".join(lines[i + 1:])
            return front_matter, rest

    return None, None


def parse_inline_tags(raw: str) -> list[str]:
    tags = []
    for part in raw.split(","):
        tag = part.strip().strip('"').strip("'")
        if tag:
            tags.append(tag)
    return tags


def build_tags_line(tags: list[str]) -> str:
    quoted = ", ".join(f'"{tag}"' for tag in tags)
    return f"tags: [{quoted}]"


def update_file(path: Path) -> bool:
    text = path.read_text(encoding="utf-8-sig")

    front_matter, rest = split_front_matter(text)
    if front_matter is None:
        print(f"SKIP: no front matter: {path}")
        return False

    all_tags = set()

    item_blocks = re.split(r'\n\s+- id:\s+', front_matter)

    for block in item_blocks[1:]:
        if not re.search(r'^\s+visibility:\s*"public-wire"\s*$', block, re.MULTILINE):
            continue

        for item_match in ITEM_TAGS_RE.finditer(block):
            raw_tags = item_match.group(1)
            all_tags.update(parse_inline_tags(raw_tags))

    if not all_tags:
        print(f"SKIP: no item tags found: {path.name}")
        return False

    sorted_tags = sorted(all_tags)
    new_tags_line = build_tags_line(sorted_tags)

    if PAGE_TAGS_RE.search(front_matter):
        new_front_matter = PAGE_TAGS_RE.sub(new_tags_line, front_matter, count=1)
    else:
        if re.search(r'^weeks:\s*\[.*?\]\s*$', front_matter, re.MULTILINE):
            new_front_matter = re.sub(
                r'^(weeks:\s*\[.*?\]\s*)$',
                r'\1\n' + new_tags_line,
                front_matter,
                count=1,
                flags=re.MULTILINE,
            )
        elif re.search(r'^edition:\s*.*$', front_matter, re.MULTILINE):
            new_front_matter = re.sub(
                r'^(edition:\s*.*)$',
                r'\1\n' + new_tags_line,
                front_matter,
                count=1,
                flags=re.MULTILINE,
            )
        else:
            print(f"SKIP: could not find insertion point: {path.name}")
            return False

    new_text = f"---\n{new_front_matter.rstrip()}\n---\n{rest}"

    if new_text != text:
        path.write_text(new_text, encoding="utf-8", newline="\n")
        print(f"UPDATED: {path.name} -> {len(sorted_tags)} tags")
        return True

    print(f"OK: already up to date: {path.name}")
    return False


def main() -> int:
    if not WIRES_DIR.exists():
        print(f"ERROR: wires directory not found: {WIRES_DIR}")
        return 1

    files = sorted(WIRES_DIR.glob("*.md"))

    if not files:
        print("ERROR: no markdown files found.")
        return 1

    changed = 0

    for path in files:
        if path.name.startswith("_index"):
            continue
        if update_file(path):
            changed += 1

    print()
    print(f"Done. Updated {changed} file(s).")
    return 0


if __name__ == "__main__":
    sys.exit(main())