"""Собирает app/data/questions.json из текстового файла с вопросами.

Использование:
    python seed_questions.py
    python seed_questions.py --group junior --source "Задания...\\Младшая.txt"
"""

import argparse
import json
import re
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
DEFAULT_SOURCE = BASE_DIR / "Задания на диагностику по уровню группы" / "Подготовиьельная.txt"
DEFAULT_OUTPUT = BASE_DIR / "app" / "data" / "questions.json"

QUESTION_RE = re.compile(r"^(\d+)[.)]\s*(.+)$")


def parse_blocks(text):
    """Разбивает текст на блоки: непустые строки без номера — заголовок блока,
    строки "1. ..." — вопросы."""
    blocks = []
    current = None
    title_parts = []

    for raw_line in text.splitlines():
        line = raw_line.strip()
        if not line:
            continue

        match = QUESTION_RE.match(line)
        if match:
            if current is None:
                current = {"title": " ".join(title_parts).strip(), "questions": []}
                blocks.append(current)
                title_parts = []
            current["questions"].append(match.group(2).strip())
        else:
            if current is not None and current["questions"]:
                current = None
                title_parts = [line]
            else:
                title_parts.append(line)

    return blocks


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, default=DEFAULT_SOURCE)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--group", default="preparatory")
    args = parser.parse_args()

    text = args.source.read_text(encoding="utf-8")
    blocks = parse_blocks(text)
    if not blocks:
        raise SystemExit(f"В файле не найдено вопросов: {args.source}")

    total = sum(len(block["questions"]) for block in blocks)
    data = {
        "group_level": args.group,
        "source": args.source.name,
        "blocks": blocks,
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(
        json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(f"Блоков: {len(blocks)}, вопросов: {total} -> {args.output}")


if __name__ == "__main__":
    main()
