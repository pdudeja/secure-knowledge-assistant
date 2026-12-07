#!/usr/bin/env python3
from pathlib import Path

from ska.config import settings
from ska.index_store import KnowledgeIndex


def main() -> None:
    corpus = Path(settings.ska_corpus_dir)
    idx = KnowledgeIndex()
    n = idx.rebuild(corpus)
    print(f"Indexed {n} chunks from {corpus}")


if __name__ == "__main__":
    main()