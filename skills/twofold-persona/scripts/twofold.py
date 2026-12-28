"""Twofold Persona — local import, grounded extraction and portable export."""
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

PAGES = {
    "profile": ("persona/profile.md", "人物底色"),
    "behavior": ("persona/behavior.md", "不同情境下的表现"),
    "experiences": ("persona/experiences.md", "个人经历"),
    "relationship": ("relationship/profile.md", "这段关系"),
    "memory": ("relationship/memory.md", "共同经历与约定"),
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
        raise ValueError(f"拒绝覆盖 {path}。请为这次运行指定新的目录或文件")


def batches(records, limit):
    batch, size = [], 0
    for rec in records:
        line = encode(rec) + "\n"
        if len(line) > limit:
            raise ValueError(f"{rec['id']} 单条超出批次大小，请调大 --chars 或拆分长消息")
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
        raise ValueError("--chars 至少 500")
    chunks = list(batches(records, args.chars))
    work.mkdir(parents=True, mode=0o700)
    parts = work / "batches"
    parts.mkdir()
    for number, chunk in enumerate(chunks, 1):
        (parts / f"{number:05}.jsonl").write_text(chunk, encoding="utf8")
    save(work / "sources.json", index)
    save(work / "summary.json", {"counts": counts, "batches": len(chunks)})
    print(encode(counts), f"共 {len(chunks)} 批。来源索引和文本仅放在私人工作目录。")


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
                raise ValueError("重复或无效的来源编号")
            if record.get("who") not in ("self", "peer", "note"):
                raise ValueError(f"{key} 说话人无效")
            db[key] = record
    if set(db) != set(load(work / "sources.json")):
        raise ValueError("批次和来源索引不一致")
    return db


def validate(result, db):
    if not isinstance(result, dict) or set(result) != {"claims", "examples"}:
        raise ValueError("提取结果必须只包含 claims 和 examples")
    if not all(isinstance(value, list) for value in result.values()):
        raise ValueError("claims 和 examples 必须是数组")
    for i, claim in enumerate(result["claims"], 1):
        error = f"观察 {i}："
        if not isinstance(claim, dict) or set(claim) != {"section", "text", "refs"}:
            raise ValueError(error + "请提供 section、text 和 refs")
        section, text, refs = claim["section"], claim["text"], claim["refs"]
        if section not in (*PAGES, "review"):
            raise ValueError(error + "未知栏目")
        if (not isinstance(text, str) or not 1 <= len(text.strip()) <= 240
                or len(text.splitlines()) != 1 or redact(text) != text):
            raise ValueError(error + "需单行非空描述，至多 240 字，遮盖敏感信息")
        if (not isinstance(refs, list) or not 1 <= len(refs) <= 8
                or not all(isinstance(ref, str) and ref in db for ref in refs)
                or len(set(refs)) != len(refs)):
            raise ValueError(error + "来源不存在、重复或数量超限")
        roles = {db[ref]["who"] for ref in refs}
        if section in ("profile", "behavior", "experiences") and roles == {"peer"}:
            raise ValueError(error + "不能仅凭对方发言确定本人资料")
        if section == "memory" and "note" not in roles and not {"self", "peer"} <= roles:
            raise ValueError(error + "共同记忆需要双方或补充材料的依据")
    for key in result["examples"]:
        r = db.get(key, {}) if isinstance(key, str) else {}
        prior = db.get(r.get("reply_to"), {})
        if r.get("who") != "self" or prior.get("who") != "peer":
            raise ValueError("样本必须指向紧随对方发言的本人回复")
    return result


def analyze(args):
    fresh(args.output)
    instructions = POLICY.read_text(encoding="utf8")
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
            raise ValueError(f"第 {n} 批未完成，请用 analyze 续跑。{exc}") from exc
        for key in merged:
            merged[key].extend(result[key])
        print(f"已处理第 {n} 批", flush=True)
    save(args.output, merged)


def plain(text):
    # Keep each quotation on a single data line; neutralize embedded Markdown links.
    return " ".join(text.split()).translate(str.maketrans("[]<>`", "［］＜＞｀"))


def render(db, data):
    lines = {name: [f"# {title}", ""] for name, (_, title) in PAGES.items()}
    review = ["# 私人复核单", "", "M 编号在 batches/ 中查原话，sources.json 可定位输入文件。",
              "导入校验仅核对格式、引用和部分归属，请复核内容、第三人信息、时效与授权。", ""]
    unique = set()
    for item in data["claims"]:
        section, text = item["section"], plain(item["text"])
        if (section, text) in unique:
            continue
        unique.add((section, text))
        target = review if section == "review" else lines[section]
        target.append(f"- {text}  〔依据 {'、'.join(item['refs'])}〕")
    files = {}
    for name, (path, _) in PAGES.items():
        files[path] = "\n".join(lines[name] if len(lines[name]) > 2 else
                                lines[name] + ["暂无可靠记录，不作推断。"])
    samples = ["# 这段关系的对话样本", "", "仅学习本人的表达。对方的发言只提供语境。"]
    keys = list(dict.fromkeys(data["examples"]))
    for key in keys[:6]:
        answer = db[key]
        q = db[answer["reply_to"]]
        samples += ["", f"> 对方（{q['id']}） {plain(q['text'])}",
                    ">", f"> 本人（{key}） {plain(answer['text'])}"]
    if not keys:
        samples.append("\n没有选定样本。")
    if len(keys) > 6:
        review.append(f"\n样本候选 {len(keys)} 条，日常提示只保留前六条。")
    review += ["", "## 使用前核对", "",
               "- [ ] 双方的兴趣、称呼与说话样本没有对调。",
               "- [ ] 逐条核对依据。旧提议没有覆盖改期，猜测没有进入真人经历。",
               "- [ ] 比较跨批次资料，删去重复或矛盾的旧结论，排除不该展示的原话和第三方隐私。"]
    files["relationship/examples.md"] = "\n".join(samples)
    return files, "\n".join(review)


def build(args):
    fresh(args.out)
    if (args.out.resolve().is_relative_to(args.work.resolve()) or
            args.work.resolve().is_relative_to(args.out.resolve())):
        raise ValueError("私人工作区与角色目录必须分开")
    db = records_by_id(args.work)
    data = validate(load(args.analysis), db)
    if not any(c["section"] != "review" for c in data["claims"]) and not data["examples"]:
        raise ValueError("未找到可用于模拟的资料，请检查提取结果")
    files, review = render(db, data)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=args.out.parent) as tmp:
        draft = Path(tmp) / "draft"
        for name, text in files.items():
            path = draft / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text + "\n", encoding="utf8")
        (draft / "media").mkdir()
        shutil.copyfile(SKILL / "assets" / "media.md", draft / "media" / "INDEX.md")
        shutil.copyfile(SKILL / "assets" / "runtime.py", draft / "runtime.py")
        runtime.set_mode(draft, "off")
        runtime.snapshot(draft, True)
        fresh(args.out)
        review_path = args.work / ("review-" + args.out.name + ".md")
        if review_path.exists():
            review_path = args.work / ("review-" + draft.parent.name + ".md")
        with review_path.open("x", encoding="utf8") as f:
            f.write(review + "\n")
        draft.rename(args.out)
    print(f"已生成 {args.out}，默认关闭推演。复核单 {review_path}")


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    commands = cli.add_subparsers(dest="cmd", required=True)
    for op in ("inspect", "prepare", "auto"):
        parser = commands.add_parser(op)
        parser.add_argument("input", type=Path, nargs="+")
        if op != "inspect":
            parser.add_argument("--person", required=True)
            parser.add_argument("--partner", required=True)
            parser.add_argument("--notes", type=Path, action="append", default=[])
            parser.add_argument("--chars", type=int, default=12000)
            if op == "prepare":
                parser.add_argument("--work", type=Path, required=True)
            else:
                parser.add_argument("--dest", type=Path, required=True)
                parser.add_argument("--model", required=True)
                parser.add_argument("--port", type=int, default=11434)
    parser = commands.add_parser("analyze")
    parser.add_argument("--work", type=Path, required=True)
    parser.add_argument("--model", required=True)
    parser.add_argument("--port", type=int, default=11434)
    parser.add_argument("--output", type=Path, required=True)
    parser = commands.add_parser("build")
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
        raise SystemExit(f"未完成：{exc}")
