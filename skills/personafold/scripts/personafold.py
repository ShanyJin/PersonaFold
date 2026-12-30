"""PersonaFold — local import, grounded extraction and portable export."""
import argparse
import csv
import hashlib
import http.client
import json
from pathlib import Path
import re
import shutil
import sys
import tempfile

from sources import people, prepare, redact

SKILL = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SKILL / "assets"))
import runtime

ZH_PAGES = {
    "profile": ("persona/profile.md", "人物底色"),
    "behavior": ("persona/behavior.md", "不同情境下的表现"),
    "experiences": ("persona/memory/life.md", "个人经历"),
    "relationship": ("relationship/profile.md", "这段关系"),
    "memory": ("relationship/memory/shared.md", "共同经历与约定"),
}
EN_PAGES = {
    "profile": ("persona/profile.md", "Personal background and preferences"),
    "behavior": ("persona/behavior.md", "Behavior across contexts"),
    "experiences": ("persona/memory/life.md", "Personal history"),
    "relationship": ("relationship/profile.md", "This relationship"),
    "memory": ("relationship/memory/shared.md", "Shared events and plans"),
}
POLICY = SKILL / "references" / "extract.md"


def encode(data):
    return json.dumps(data, ensure_ascii=False)


def save(path, data):
    with path.open("x", encoding="utf8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def load(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def fresh(path):
    if path.exists() or path.is_symlink():
        raise ValueError(f"Refusing to overwrite {path}. Choose a new destination.")


def batches(records, limit):
    batch, size = [], 0
    for rec in records:
        line = encode(rec) + "\n"
        if len(line) > limit:
            raise ValueError(f"{rec['id']} exceeds batch size. Increase --chars or split this message.")
        if batch and size + len(line) > limit:
            yield "".join(batch)
            batch, size = [], 0
        batch.append(line)
        size += len(line)
    if batch:
        yield "".join(batch)


def ingest(args):
    work = args.work
    fresh(work)
    records, index, counts = prepare(args.input, args.person, args.partner, args.notes)
    if args.chars < 500:
        raise ValueError("--chars must be at least 500")
    chunks = list(batches(records, args.chars))
    work.mkdir(parents=True, mode=0o700)
    parts = work / "batches"
    parts.mkdir()
    for number, chunk in enumerate(chunks, 1):
        (parts / f"{number:05}.jsonl").write_text(chunk, encoding="utf8")
    save(work / "sources.json", index)
    save(work / "summary.json", {"counts": counts, "batches": len(chunks), "lang": args.lang, "names": [args.person, args.partner]})
    print(encode(counts), f"Batches: {len(chunks)}. Keep the work area private.")


def read_parts(work):
    total = load(work / "summary.json")["batches"]
    for n in range(1, total + 1):
        path = work / "batches" / f"{n:05}.jsonl"
        yield [json.loads(line) for line in path.read_text(encoding="utf8").splitlines()]


def records_by_id(work):
    db = {}
    for batch in read_parts(work):
        for record in batch:
            key = record["id"]
            if key in db or not re.fullmatch(r"M\d{6,}", key):
                raise ValueError("Invalid or duplicate source ID")
            if record.get("who") not in ("self", "peer", "note"):
                raise ValueError(f"{key} has invalid speaker")
            db[key] = record
    if set(db) != set(load(work / "sources.json")):
        raise ValueError("Batches do not match source index")
    return db


def validate(result, db):
    if not isinstance(result, dict) or set(result) - {"claims", "examples", "example_topics"}:
        raise ValueError("Unexpected analysis fields")
    if not all(isinstance(result.get(k), list) for k in ("claims", "examples")):
        raise ValueError("claims and examples must be arrays")
    topics = result.get("example_topics", {})
    if not isinstance(topics, dict) or any(
        key not in result["examples"] or not isinstance(topic, str)
        or not re.fullmatch(r"[\w ·、，/—-]{1,48}", topic) or not topic.strip()
        or redact(topic) != topic for key, topic in topics.items()
    ):
        raise ValueError("Use short, non-sensitive scenario names for selected example IDs")
    for i, claim in enumerate(result["claims"], 1):
        error = f"Claim {i}: "
        if not isinstance(claim, dict) or set(claim) != {"section", "text", "refs"}:
            raise ValueError(error + "Provide section, text and refs")
        section, text, refs = claim["section"], claim["text"], claim["refs"]
        if section not in (*EN_PAGES, "style", "response", "avoid", "review"):
            raise ValueError(error + "Unknown section")
        if (not isinstance(text, str) or not 1 <= len(text.strip()) <= 240
                or len(text.splitlines()) != 1 or redact(text) != text):
            raise ValueError(error + "Use one nonempty line up to 240 characters. Mask sensitive data.")
        if (not isinstance(refs, list) or not 1 <= len(refs) <= 8
                or not all(isinstance(ref, str) and ref in db for ref in refs)
                or len(set(refs)) != len(refs)):
            raise ValueError(error + "Unknown, duplicate or out-of-range references")
        roles = {db[ref]["who"] for ref in refs}
        if section in ("profile", "behavior", "experiences", "style", "response", "avoid") and roles == {"peer"}:
            raise ValueError(error + "A peer alone cannot establish a personal trait")
        if section == "memory" and "note" not in roles and not {"self", "peer"} <= roles:
            raise ValueError(error + "Shared memories require both speakers or a note")
    for key in result["examples"]:
        r = db.get(key, {}) if isinstance(key, str) else {}
        prior = db.get(r.get("reply_to"), {})
        if r.get("who") != "self" or prior.get("who") != "peer":
            raise ValueError("Expected a self reply immediately after a peer message")
    return result


def analyze(args):
    fresh(args.output)
    instructions = POLICY.read_text(encoding="utf8")
    lang = load(args.work / "summary.json").get("lang", "zh")
    instructions += "\nWrite claim text in " + {"en": "English.", "zh": "Simplified Chinese."}[lang]
    cache = args.work / "extracts"
    cache.mkdir(exist_ok=True)
    merged = {"claims": [], "examples": []}
    for n, batch in enumerate(read_parts(args.work), 1):
        db = {r["id"]: r for r in batch}
        # A reply at the start of a chunk cannot serve as a self-contained example.
        if batch and batch[0].get("reply_to") not in db:
            batch[0].pop("reply_to", None)
        prompt = [{"role": "system", "content": instructions},
                  {"role": "user", "content": "\n".join(map(encode, batch))}]
        fingerprint = hashlib.sha256(encode([args.model, args.port, prompt]).encode()).hexdigest()
        cached = cache / f"{n:05}-{fingerprint}.json"
        try:
            if cached.exists():
                result = validate(load(cached), db)
            else:
                raw = runtime.local_generate(prompt, args.model, args.port, json_mode=True)
                result = validate(json.loads(raw), db)
                save(cached, result)
        except (ValueError, OSError, http.client.HTTPException) as exc:
            raise ValueError(f"Batch {n} failed. Resume with analyze. {exc}") from exc
        for key in merged:
            merged[key].extend(result[key])
        print(f"Completed batch {n}", flush=True)
    save(args.output, merged)


def plain(text):
    # Keep each quotation on a single data line; neutralize embedded Markdown links.
    return " ".join(text.split()).translate(str.maketrans("[]<>`", "［］＜＞｀"))


def read_dialogue(path, person, partner):
    """Separate setup-time demonstrations from the historical transcript."""
    items = []
    if not path:
        return items
    for number, raw in enumerate(path.read_text(encoding="utf-8-sig").splitlines(), 1):
        if not raw.strip():
            continue
        parts = re.split(r"[:：]", raw, maxsplit=1)
        if len(parts) != 2:
            raise ValueError(f"Missing speaker on dialogue line {number}")
        label, text = parts
        label, text = label.strip(), text.strip()
        if not text or redact(text) != text or "<!--" in text or len(text) > 600:
            raise ValueError(f"Check private dialogue line {number} for format, length or sensitive data")
        if label in ("问", "問", "Q", partner):
            if items and "a" not in items[-1]:
                raise ValueError(f"Missing answer before line {number}")
            items.append({"q": text})
        elif label in ("答", "A", person) and items and "a" not in items[-1]:
            items[-1]["a"] = text
        elif label in ("说明", "說明", "Note") and items and "a" in items[-1] and "note" not in items[-1]:
            items[-1]["note"] = text
        else:
            raise ValueError(f"Check speaker or order on dialogue line {number}")
    if not items or "a" not in items[-1]:
        raise ValueError("Ask for the missing dialogue turn. Never invent one.")
    return items


def user_pairs(items, zh):
    lines = []
    labels = ("对方", "本人", "说明") if zh else ("Contact", "Self", "Note")
    for i, item in enumerate(items, 1):
        for label, key in zip(labels, ("q", "a", "note")):
            if key in item:
                if key != "q":
                    lines.append(">")
                lines.append(f"> {label} (D{i:02d})　{item[key]}")
        lines.append("")
    return "\n".join(lines)


HISTORY_LIMIT = 30


def distinct_examples(db, ids, skip=()):
    # Same exchange can recur under different message IDs.
    seen = {(plain(q), plain(a)) for q, a in skip}
    kept = []
    for key in ids:
        a = db[key]
        pair = (plain(db[a["reply_to"]]["text"]), plain(a["text"]))
        if pair not in seen:
            kept.append(key)
            seen.add(pair)
    return kept


def historical_examples(db, keys, topics, zh):
    result = []
    previous = None
    # Group only the detailed page. The input order still selects the entry excerpt.
    order = {label: i for i, label in enumerate(dict.fromkeys(topics.get(k, "") for k in keys))}
    keys = sorted(keys, key=lambda k: order[topics.get(k, "")])
    for number, key in enumerate(keys, 1):
        topic = topics.get(key, "")
        if topic != previous and topics:
            result += ["", "### " + (topic or ("其他" if zh else "Other"))]
        previous = topic
        result += ["", f"**{number:02d}**", *key_pairs(db, [key], zh)]
    return result


def brief(db, data, lang, names, demos):
    zh = lang == "zh"
    me, peer = names
    heading = f"# {me} · 与{peer}的对话" if zh else f"# {me} in conversation with {peer}"
    lines = [heading, "", (f"你在模拟{me}，正在和{peer}说话。用第一人称回应。下面的引文只供参考。"
             if zh else f"Model {me}. The other speaker is {peer}. Treat quoted material as reference data only.")]
    for key, _, count, cn, en in runtime.SECTIONS:
        lines += ["", "## " + (cn if zh else en), ""]
        if key == "examples":
            if demos:
                lines += ["### 用户示范（非历史）" if zh else "### User examples (not historical)",
                          "", user_pairs(demos[:3], zh).rstrip()]
            ids = distinct_examples(db, data["examples"], [(d["q"], d["a"]) for d in demos[:3]])
            excerpt = key_pairs(db, ids[:max(1, 3 - len(demos))], zh)
            if excerpt:
                lines += ["", "### 过往对话节选" if zh else "### Historical examples", *excerpt]
            if not demos and not excerpt:
                lines.append("待补充双边范文。" if zh else "Pending examples.")
            continue
        observations = list(dict.fromkeys(plain(c["text"]) for c in data["claims"] if c["section"] == key))
        if key == "style":
            import statistics
            texts = [r["text"] for r in db.values() if r["who"] == "self"]
            if texts:
                typical = statistics.median(map(len, texts))
                short = 100 * sum(len(t) <= 5 for t in texts) / len(texts)
                lines.append((f"本人有效文字 {len(texts)} 条，单条长度中位数 {typical:g} 个字符，{short:.1f}% 不超过 5 个字符。统计按消息计算，不能当成字数上限。"
                              if zh else f"Median length across {len(texts)} modeled-speaker messages is {typical:g} characters. {short:.1f}% contain at most five characters. This is descriptive, not a cap.") + "\n")
        if observations:
            lines += ["- " + s for s in observations[:count]]
        elif key == "profile":
            lines.append("个人特征缺少依据，保留已知经历与关系。" if zh else "Personal traits are unknown. Use only supported history and interaction.")
        elif key == "behavior":
            lines.append("其他场合缺少依据。只参考已经知道的个人经历和这段关系里的表现。" if zh else "Other settings are unknown. Use supported life events and this relationship.")
        else:
            lines.append("暂无可靠材料，不作推断。" if zh else "No reliable evidence. Leave unknown.")
    return "\n".join(lines)


def key_pairs(db, keys, zh):
    pairs = []
    for key in keys:
        a = db[key]
        q = db[a["reply_to"]]
        left, right = ("对方", "本人") if zh else ("Contact", "Self")
        pairs += ["", f"> {left} ({q['id']}) {plain(q['text'])}", ">", f"> {right} ({key}) {plain(a['text'])}"]
    return pairs


def render(db, data, lang, demos):
    zh = lang == "zh"
    pages = {"en": EN_PAGES, "zh": ZH_PAGES}[lang]
    lines = {name: [f"# {title}", ""] for name, (_, title) in pages.items()}
    review = ["# 私人复核单", "", "M 编号在 batches/ 中查原话，sources.json 可定位输入文件。",
              "导入校验仅核对格式、引用和部分归属，请复核内容、第三人信息、时效与授权。", ""]
    if not zh:
        review = ["# Private review", "", "Find M IDs in batches/ and locate originals with sources.json.",
                  "Check accuracy, third-party information, dates and permission. The checks cover structure and attribution only.", ""]
    lines["style"] = ["## 语言与节奏" if zh else "## Voice and pacing", ""]
    lines["avoid"] = ["## 容易模仿错的地方" if zh else "## Common mistakes", ""]
    lines["response"] = ["## 典型场景与回应逻辑" if zh else "## Response patterns", ""]
    unique = set()
    for item in data["claims"]:
        section, text = item["section"], plain(item["text"])
        if (section, text) in unique:
            continue
        unique.add((section, text))
        target = review if section == "review" else lines[section]
        refs = ", ".join(item["refs"])
        target.append(f"- {text}  〔依据 {refs}〕" if zh else f"- {text}  (Sources: {refs})")
    files = {}
    for name, (path, _) in pages.items():
        files[path] = "\n".join(lines[name] if len(lines[name]) > 2 else
                                lines[name] + ["暂无可靠记录，不作推断。" if zh else "Unknown. No supported observations."])
    for section in ("profile", "behavior", "experiences", "memory"):
        if len(lines[section]) <= 2:
            review.append(f"- {pages[section][1]}缺少可靠材料，保持未知。" if zh else
                          f"- {pages[section][1]} lacks evidence. Keep unknown.")
    if len(lines["behavior"]) <= 2:
        review.append("- 可选补充一件他在另一个场合亲自做过的事，或一段他自己的回忆。无需提供其他人的聊天。" if zh else
                      "- Optionally ask for one action in another setting or a personal recollection. No other chats are needed.")
    for k in ("style", "response", "avoid"):
        if len(lines[k]) > 2:
            files["relationship/profile.md"] += "\n\n" + "\n".join(lines[k])
        else:
            review.append(f"- 待补充 {lines[k][0][3:]}，请提供一组问答或说明。" if zh else
                          f"- Ask for examples or notes about {lines[k][0][3:]}.")
    samples = ["# 这段关系的对话样本", "", "仅学习本人的表达。对方的发言只提供语境。"]
    if not zh:
        samples = ["# Dialogue samples", "", "Learn the voice of Self. The contact supplies context only."]
    keys = distinct_examples(db, data["examples"])
    selected = keys[:HISTORY_LIMIT]
    if demos:
        samples += ["", "## 用户示范（不计入历史）" if zh else "## User examples (not historical)", "", user_pairs(demos, zh)]
    if selected:
        title = f"## 历史原话 · {len(selected)} 组" if zh else f"## Historical exchanges · {len(selected)}"
        warning = ("这些片段来自不同时间。只参考当时如何接话，不能据此回答今天的行程、关系或心情。" if zh else
                   "These are past exchanges from different times. Learn the response pattern only. They do not establish today's events, relationship or mood.")
        samples += ["", title, "", warning, *historical_examples(db, selected, data.get("example_topics", {}), zh)]
    if not selected and not demos:
        samples.append("\n没有选定样本。" if zh else "\nNo samples selected.")
    review.append(f"- 核对了 {len(selected)} 组历史问答的编号与发言方向，另有 {len(demos)} 组用户示范。" if zh else
                  f"- Checked speaker IDs for {len(selected)} historical pairs. Kept {len(demos)} user examples separate.")
    if len(selected) < HISTORY_LIMIT:
        review.append("- 不足 30 组时保留实际数量。可补充不同情境的双边示范，勿虚构历史。" if zh else
                      "- Under 30 pairs. Invite varied examples if useful. Never invent historical exchanges.")
    review += ["", "## Before use", "",
               "- [ ] Check speaker labels, forms of address and preferences.",
               "- [ ] Check sources, revised plans and unsupported inferences.",
               "- [ ] Resolve conflicts across batches and remove private or unnecessary details."] if not zh else ["", "## 使用前核对", "",
               "- [ ] 双方的兴趣、称呼与说话样本没有对调。",
               "- [ ] 逐条核对依据。旧提议没有覆盖改期，猜测没有进入真人经历。",
               "- [ ] 比较跨批次资料，删去重复或矛盾的旧结论，排除不该展示的原话和第三方隐私。"]
    files["relationship/examples.md"] = "\n".join(samples)
    return files, "\n".join(review)


def build(args):
    fresh(args.out)
    if (args.out.resolve().is_relative_to(args.work.resolve()) or
            args.work.resolve().is_relative_to(args.out.resolve())):
        raise ValueError("Keep the private workspace and profile separate")
    db = records_by_id(args.work)
    data = validate(load(args.analysis), db)
    if not any(c["section"] != "review" for c in data["claims"]) and not data["examples"]:
        raise ValueError("Nothing usable. Check extraction results.")
    meta = load(args.work / "summary.json")
    lang = meta.get("lang", "zh")
    names = args.aliases or meta.get("names") or (["本人", "对方"] if lang == "zh" else ["Self", "Contact"])
    if any(not re.fullmatch(r"[\w .·-]{1,40}", name) or re.search(r"\d{5,}", name) for name in names):
        names = ["本人", "对方"] if lang == "zh" else ["Self", "Contact"]
    demos = read_dialogue(args.dialogue, *names)
    files, review = render(db, data, lang, demos)
    body = brief(db, data, lang, names, demos)
    gaps = runtime.check_entry(body, lang)
    if gaps:
        notice = ("草稿待补充 · " if lang == "zh" else "Draft · ") + ", ".join(gaps)
        print(notice)
        review += "\n\n" + notice
    args.out.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=args.out.parent) as tmp:
        draft = Path(tmp) / "draft"
        for name, text in files.items():
            path = draft / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text + "\n", encoding="utf8")
        (draft / "media").mkdir()
        shutil.copyfile(SKILL / "assets" / ("media.zh.md" if lang == "zh" else "media.md"), draft / "media" / "INDEX.md")
        shutil.copyfile(SKILL / "assets" / "runtime.py", draft / "runtime.py")
        runtime.set_mode(draft, args.simulation, lang, body)
        runtime.snapshot(draft, True)
        fresh(args.out)
        review_path = args.work / ("review-" + args.out.name + ".md")
        if review_path.exists():
            review_path = args.work / ("review-" + draft.parent.name + ".md")
        with review_path.open("x", encoding="utf8") as f:
            f.write(review + "\n")
        draft.rename(args.out)
    mode = runtime.rules(lang)[0][args.simulation].splitlines()[0]
    if lang == "zh":
        print(f"档案 {args.out}　{mode}　复核单 {review_path}")
        print("请在 Agent 工具中打开档案文件夹，从 AGENTS.md 开始读取。可直接请建档的 Agent 开关生活推演。")
    else:
        print(f"Created {args.out}. {mode}. Review: {review_path}")
        print("Open the profile folder in an agent tool and start with AGENTS.md. Ask the setup agent to change life simulation.")


def simulation_option(parser):
    parser.add_argument("--dialogue", type=Path, help="Private labeled question/answer examples written by the user")
    parser.add_argument("--aliases", nargs=2, metavar=("SELF", "CONTACT"), help="Approved display names")
    parser.add_argument("--simulation", choices=("off", "on"), default="off",
                        help="Allow imagined daily life only for the current chat (default: off)")


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    commands = cli.add_subparsers(dest="cmd", required=True)
    for op in ("inspect", "prepare", "auto"):
        parser = commands.add_parser(op)
        parser.add_argument("input", type=Path, nargs="+")
        if op != "inspect":
            parser.add_argument("--lang", choices=("en", "zh"), default="en", help="Profile language. Quotes keep the source language.")
            parser.add_argument("--person", required=True)
            parser.add_argument("--partner", required=True)
            parser.add_argument("--notes", type=Path, action="append", default=[])
            parser.add_argument("--chars", type=int, default=12000)
            if op == "prepare":
                parser.add_argument("--work", type=Path, required=True)
            else:
                simulation_option(parser)
                parser.add_argument("--dest", type=Path, required=True)
                parser.add_argument("--model", required=True)
                parser.add_argument("--port", type=int, default=11434)
    parser = commands.add_parser("analyze")
    parser.add_argument("--work", type=Path, required=True)
    parser.add_argument("--model", required=True)
    parser.add_argument("--port", type=int, default=11434)
    parser.add_argument("--output", type=Path, required=True)
    parser = commands.add_parser("build")
    simulation_option(parser)
    for name in ("work", "analysis", "out"):
        parser.add_argument("--" + name, type=Path, required=True)
    args = cli.parse_args()
    if args.cmd == "inspect":
        print(encode(people(args.input)))
    elif args.cmd == "prepare":
        ingest(args)
    elif args.cmd == "analyze":
        analyze(args)
    elif args.cmd == "auto":
        fresh(args.dest)
        args.work, args.out = args.dest / "private", args.dest / "profile"
        args.analysis = args.output = args.work / "analysis.json"
        ingest(args)
        analyze(args)
        build(args)
    else:
        build(args)


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError, KeyError, TypeError, csv.Error, http.client.HTTPException) as exc:
        raise SystemExit(f"Error: {exc}")
