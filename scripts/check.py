#!/usr/bin/env python3
"""Подсветить штампы и изменения в двух версиях русского текста. Python 3.9+."""
import argparse
import re
import sys
from collections import Counter
from pathlib import Path

# First protect technical literals so their digits don't count as amounts.
TECH = re.compile(
    r"(?P<code>```[\s\S]*?```|`[^`\n]+`)"
    r"|(?P<link>https?://[^\s<>\"«»]+|(?<=\]\()[^\s)]+|(?<![\w.+-])[\w.+-]+@[\w.-]+\.\w+)"
    r"|(?P<slot>\{\{[^{}\n]+\}\}|\$?\{[\w.:-]+\}|%\([\w.]+\)[sdif]|%(?:\d+\$)?[sdif]|%[\w.]+%)"
)
# Match the longest applicable expression, including units and common limits.
LIMIT = r"(?:\b(?:не более|не менее|не позднее|от|до|свыше|около|почти|более|менее|в среднем|ровно)\s+|[≤≥<>≈]\s*)?"
NUMBER = r"(?:\d{1,2}[./]\d{1,2}[./]\d{2,4}|\d{4}-\d{2}-\d{2}|\d{1,2}:\d{2}(?::\d{2})?|(?:\d{1,3}(?:[ \u00a0\u202f]\d{3})+|\d+)(?:[.,]\d+)?)"
UNIT = (r"(?:[ \u00a0\u202f]*(?:%|₽|€|\$|руб(?:лей|ль|ля)?\b\.?|RUB\b|USD\b|EUR\b|"
        r"(?:тыс|млн|млрд|минут[ыау]?|час(?:а|ов)?|день|дня|дней|суток|недел[ьяию]|"
        r"месяц(?:а|ев)?|год[ау]?|лет|раза?|января|февраля|марта|апреля|мая|июня|июля|"
        r"августа|сентября|октября|ноября|декабря)\b))?")
VALUE = re.compile(LIMIT + r"(?:[+−]|(?<!\d)-)?[₽€$]?" + NUMBER + UNIT, re.I)
STYLE = [
    ("Можно начать со следующей мысли?", r"\b(?:в современном мире|в эпоху стремительных перемен|ни для кого не секрет|давайте разбер[её]мся|стоит отметить|важно подчеркнуть)\b"),
    ("Что именно изменилось?", r"\b(?:открывает новые горизонты|на качественно новый уровень|уникальн\w* возможност\w*|безграничн\w* возможност\w*|революционн\w* решени\w*)\b"),
    ("Можно назвать действие глаголом?", r"\b(?:в целях осуществления|на предмет наличия|по вопросу осуществления|было принято решение о|осуществить|произвести)\s+[а-яё]+(?:ни[еяюи]|цию|ку)\b"),
    ("Нужен ли этот контраст?", r"\bне (?:просто|про)\b[^.!?\n]{1,100}?(?:,\s*а\b|[—–]\s*это\b)"),
    ("Это часть текста или реплика помощника?", r"(?im:^[ \t]*(?:вот (?:готовый|исправленный|обновл[её]нный) вариант|если хотите, (?:я )?могу|конечно[!,] вот)\b)"),
    ("Проверь следы копирования", r"\bturn\d+(?:search|view|file)\d+\b|[\u200b\ufeff]"),
]
CAVEAT = re.compile(
    r"\b(?:не|ни|без|только|кроме|если|пока|возможно|при условии|по предварительным данным|"
    r"планиру(?:ю|ем|ют|ет|ется)|предположительно|ориентировочно|автоматически)\b", re.I
)
LABELS = {"caveat": "Условия и оговорки", "link": "Ссылки и адреса", "slot": "Переменные", "code": "Код", "value": "Числа с контекстом"}


def extract(text):
    facts = {key: Counter() for key in LABELS}

    def protect(match):
        token = match.group()
        if match.lastgroup == "link":
            token = token.rstrip(".,!?…:;")
            while token.endswith(")") and token.count(")") > token.count("("):
                token = token[:-1]
        facts[match.lastgroup][token] += 1
        return re.sub(r"[^\n]", " ", match.group())

    prose = TECH.sub(protect, text)
    for m in VALUE.finditer(prose):
        token = re.sub(r"\s+", " ", m.group().lower())
        token = re.sub(r"(?<=\d) (?=\d|[%₽€$])", "", token)
        facts["value"][token] += 1
    facts["caveat"].update(m.group().lower() for m in CAVEAT.finditer(prose))
    return facts, prose


def review(before, after):
    facts, prose = extract(after)
    if before is not None:
        old, _ = extract(before)
        for key, label in LABELS.items():
            for mark, changes in (("−", old[key] - facts[key]), ("+", facts[key] - old[key])):
                for token, count in changes.items():
                    short = token if len(token) <= 100 else token[:95] + "[...]"
                    yield f"{label} {mark} {short!r}" + (f" ×{count}" if count > 1 else "")
    findings = []
    for hint, pattern in STYLE:
        for m in re.finditer(pattern, prose, re.I):
            findings.append((m.start(), hint, m.group()))
    for pos, hint, quote in sorted(findings):
        line = prose.count("\n", 0, pos) + 1
        yield f"Строка {line}. {hint} {quote!r}"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("first", type=Path, help="текст или исходник в UTF-8")
    parser.add_argument("second", type=Path, nargs="?", help="редакция в UTF-8")
    args = parser.parse_args()
    try:
        first = args.first.read_text(encoding="utf-8-sig")
        second = args.second.read_text(encoding="utf-8-sig") if args.second else None
    except (OSError, UnicodeError) as err:
        parser.error(str(err))
    issues = list(review(first, second) if second is not None else review(None, first))
    print("\n".join(issues) or "По формальным признакам замечаний нет.")
    if second is not None:
        print("Сверь вручную, к чему относятся числа, сохранились ли условия, отрицания и смысл.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
