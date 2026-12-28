"""Normalize local transcripts. Source names and line numbers stay in the work area."""
from collections import Counter
import csv
import io
import json
from pathlib import Path
import re

EXT = {".txt", ".md", ".csv", ".tsv", ".json", ".jsonl"}
LINE = re.compile(
    r"^(?:\[?((?:\d{4}[-/年]\d{1,2}[-/月]\d{1,2}日?(?:[ T]\d{1,2}:\d\d(?::\d\d)?)?"
    r"|\d{1,2}:\d\d(?::\d\d)?))\]?\s*[- ]?\s*)?([^:：\n]{1,64})[:：]\s*(.*)$")
NAMES = ("sender", "from", "speaker", "author", "name", "role", "发送者", "发言人", "昵称")
TEXT = ("text", "content", "message", "body", "内容", "消息", "消息内容")
DATES = ("time", "timestamp", "date", "created_at", "时间", "日期")


def redact(s):
    s = re.sub(r"[\w.+-]+@[\w.-]+\.\w+", "[邮箱]", s)
    s = re.sub(r"(?<!\d)(?:\+?86[- ]?)?1[3-9]\d{9}(?!\d)", "[电话]", s)
    s = re.sub(r"(?<!\d)\d{17}[\dxX](?!\d)", "[证件号]", s)
    return re.sub(r"(?i)(密码|口令|验证码|password|api[_ -]?key|token)\s*[是:：=]\s*\S+",
                  r"\1 [已遮盖]", s)


def paths(inputs):
    seen = set()
    for src in inputs:
        if src.is_symlink() or not src.exists():
            raise ValueError(f"Missing or symbolic link: {src}")
        root = src.resolve()
        candidates = sorted(root.rglob("*")) if root.is_dir() else [root]
        for path in candidates:
            if root.is_dir() and (path.is_symlink() or not path.is_file() or
                    not path.resolve().is_relative_to(root) or
                    any(part.startswith(".") for part in path.relative_to(root).parts)):
                continue
            if path.suffix.lower() not in EXT:
                raise ValueError(f"Unsupported file {path.name}. Select chat files or convert them first.")
            if path.resolve() in seen:
                raise ValueError(f"Duplicate input {path.name}")
            seen.add(path.resolve())
            yield path


def field(row, names):
    return next((row[k] for k in names if k in row and row[k] is not None), "")


def rows(path):
    text = path.read_text(encoding="utf-8-sig")
    ext = path.suffix.lower()
    if ext in {".txt", ".md"}:
        for n, line in enumerate(text.splitlines(), 1):
            if not line.strip():
                continue
            match = LINE.fullmatch(line.strip())
            if not match:
                raise ValueError(f"{path.name} line {n} has no speaker. Use one message per line or --notes.")
            time, sender, body = match.groups()
            yield n, time or "", sender.strip(), body.strip()
        return
    if ext in {".csv", ".tsv"}:
        reader = csv.DictReader(io.StringIO(text), delimiter="\t" if ext == ".tsv" else ",")
        records = enumerate(reader, 2)
    elif ext == ".jsonl":
        records = ((n, json.loads(line)) for n, line in enumerate(text.splitlines(), 1) if line.strip())
    else:
        data = json.loads(text)
        if isinstance(data, dict):
            data = data.get("messages")
        if not isinstance(data, list):
            raise ValueError(f"{path.name} needs an array or messages array")
        records = enumerate(data, 1)
    for n, row in records:
        if not isinstance(row, dict) or None in row:
            raise ValueError(f"{path.name} record {n} is invalid")
        row = {k.strip().lower(): v for k, v in row.items()}
        sender, body = field(row, NAMES), field(row, TEXT)
        if not isinstance(sender, (str, int)) or not str(sender).strip() or not isinstance(body, str):
            raise ValueError(f"{path.name} record {n} has an invalid sender or message")
        if not any(k in row for k in TEXT):
            raise ValueError(f"{path.name} has no text field")
        yield n, str(field(row, DATES))[:40], str(sender).strip(), body.strip()


def people(inputs):
    counts = Counter()
    for path in paths(inputs):
        counts.update(sender for _, _, sender, _ in rows(path))
    if not counts:
        raise ValueError("No messages found")
    return counts


def prepare(inputs, person, partner, notes):
    if not person.strip() or not partner.strip() or person.strip() == partner.strip():
        raise ValueError("Choose two distinct speakers")
    roles = {person.strip(): "self", partner.strip(): "peer"}
    records, index = [], {}
    counts = Counter()
    previous = None

    def add(who, text, time, n, path):
        nonlocal previous
        code = f"M{len(records)+1:06d}"
        rec = dict(id=code, who=who, time=redact(time), text=redact(text))
        if previous and previous["who"] == "peer" and who == "self":
            rec["reply_to"] = previous["id"]
        records.append(rec)
        index[code] = [str(path), n]
        counts[who] += 1
        previous = rec

    for path in paths(inputs):
        previous = None
        for n, time, sender, text in rows(path):
            if sender not in roles:
                raise ValueError(f"{path.name} record {n} has an unknown speaker. Isolate a two-person chat.")
            if not text:
                previous = None
                counts["empty"] += 1
                continue
            add(roles[sender], text, time, n, path)
    if not counts["self"] or not counts["peer"]:
        raise ValueError("Both speakers must have usable messages")
    for path in paths(notes):
        if path.suffix.lower() not in {".md", ".txt"}:
            raise ValueError("Notes must be TXT or Markdown")
        for n, line in enumerate(path.read_text(encoding="utf-8-sig").splitlines(), 1):
            if line.strip():
                add("note", line.strip(), "", n, path)
    return records, index, dict(counts)
