import hashlib
import re
from pathlib import Path

import frontmatter

from ska.config import settings
from ska.models import ChunkRecord

SLUG_RE = re.compile(r"[^a-z0-9]+")


def slugify(text: str) -> str:
    s = text.strip().lower()
    s = SLUG_RE.sub("-", s).strip("-")
    return s or "section"


def subsection_number(heading: str) -> str | None:
    m = re.match(r"^(\d+(?:\.\d+)+)", heading.strip())
    return m.group(1) if m else None


def load_document(path: Path) -> tuple[dict, str]:
    post = frontmatter.load(path)
    meta = dict(post.metadata)
    body: str = post.content
    return meta, body


def should_index(meta: dict) -> bool:
    status = str(meta.get("status", "current")).lower()
    if "superseded" in status:
        return False
    return True


def split_handbook_subsections(
    meta: dict,
    body: str,
    path: Path,
) -> list[ChunkRecord]:
    lines = body.splitlines()
    chunks: list[ChunkRecord] = []
    current_chapter: str | None = None
    current_chapter_title: str | None = None
    i = 0
    while i < len(lines):
        line = lines[i]
        if line.startswith("## ") and not line.startswith("### "):
            current_chapter_title = line[3:].strip()
            current_chapter = subsection_number(current_chapter_title) or slugify(
                current_chapter_title
            )
            i += 1
            continue
        if line.startswith("### "):
            section_title = line[4:].strip()
            section_num = subsection_number(section_title)
            section_slug = section_num if section_num else slugify(section_title)
            buf = [line]
            i += 1
            while i < len(lines) and not (
                lines[i].startswith("## ") or lines[i].startswith("### ")
            ):
                buf.append(lines[i])
                i += 1
            text = "\n".join(buf).strip()
            cite = f"{current_chapter_title}, {section_num}" if section_num and current_chapter_title else section_title
            chunks.append(_chunk(meta, path, section_slug, section_title, cite, text, current_chapter_title))
            continue
        i += 1
    return chunks


def split_h2_sections(meta: dict, body: str, path: Path) -> list[ChunkRecord]:
    lines = body.splitlines()
    chunks: list[ChunkRecord] = []
    i = 0
    while i < len(lines):
        if lines[i].startswith("## "):
            section_title = lines[i][3:].strip()
            section_slug = slugify(section_title)
            buf = [lines[i]]
            i += 1
            while i < len(lines) and not lines[i].startswith("## "):
                buf.append(lines[i])
                i += 1
            text = "\n".join(buf).strip()
            version = str(meta.get("version", ""))
            title = str(meta.get("title", path.stem))
            cite = f"{title}, {section_title}"
            if version and "leave" in str(meta.get("doc_id", "")).lower():
                cite = f"{title} v{version.split('.')[0]}, {section_title}"
            chunks.append(_chunk(meta, path, section_slug, section_title, cite, text, None))
        else:
            i += 1
    return chunks


def _chunk(
    meta: dict,
    path: Path,
    section_slug: str,
    section_title: str,
    citation: str,
    text: str,
    parent_chapter: str | None,
) -> ChunkRecord:
    doc_id = str(meta["doc_id"])
    title = str(meta.get("title", path.stem))
    team = str(meta.get("team", "all"))
    version = str(meta.get("version", "1.0"))
    doc_date = str(meta.get("date", ""))
    raw = f"{doc_id}:{section_slug}:{version}:{text[:200]}"
    chunk_id = hashlib.sha256(raw.encode()).hexdigest()[:24]
    return ChunkRecord(
        chunk_id=chunk_id,
        doc_id=doc_id,
        title=title,
        team=team,
        version=version,
        doc_date=doc_date,
        section_slug=section_slug,
        section_title=section_title,
        citation=citation,
        text=text,
        parent_chapter=parent_chapter,
    )


def chunk_file(path: Path) -> list[ChunkRecord]:
    meta, body = load_document(path)
    if not should_index(meta):
        return []
    doc_id = str(meta.get("doc_id", ""))
    if doc_id == "all-employee-handbook" and settings.handbook_chunk_level == "subsection":
        return split_handbook_subsections(meta, body, path)
    return split_h2_sections(meta, body, path)


def chunk_corpus(corpus_dir: Path) -> list[ChunkRecord]:
    all_chunks: list[ChunkRecord] = []
    for path in sorted(corpus_dir.glob("*.md")):
        all_chunks.extend(chunk_file(path))
    return all_chunks