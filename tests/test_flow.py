"""Offline integration tests. Only synthetic fixtures and a loopback stub."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import threading
import unittest
from http.server import BaseHTTPRequestHandler, HTTPServer

ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / "skills/personafold"
TOOL = SKILL / "scripts/personafold.py"
EX = ROOT / "examples"
sys.path.insert(0, str(TOOL.parent))
import personafold as tf
from personafold import runtime
from sources import rows, prepare


def write(path, data):
    path.write_text(data, encoding="utf8")
    return path


class Flow(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.work = self.root / "private"
        self.out = self.root / "profile"
        self.analysis = json.loads((EX / "analysis.json").read_text(encoding="utf8"))
        self.args = [EX / "chat.txt", "--person", "岚", "--partner", "秋禾", "--lang", "zh",
                     "--notes", EX / "background.md"]

    def cli(self, *args, script=TOOL, fail=False):
        p = subprocess.run([sys.executable, "-B", script, *args], cwd=self.root,
                           capture_output=True, encoding="utf8", timeout=15,
                           env={**os.environ, "PYTHONUTF8": "1"})
        self.assertEqual(p.returncode == 0, not fail, p.stdout + p.stderr)
        return p.stderr if fail else p.stdout

    def built(self):
        self.cli("prepare", *self.args, "--work", self.work)
        self.cli("build", "--work", self.work, "--analysis", EX / "analysis.json",
                 "--out", self.out)
        return self.out / "runtime.py"

    def test_languages_and_mode_switches(self):
        for language, marker, other, title in [
            ("en", "Life simulation: ", "生活推演", "Dialogue samples"),
            ("zh", "生活推演：", "Life simulation:", "这段关系的对话样本"),
        ]:
            with self.subTest(lang=language):
                dest = self.root / language
                self.cli("--lang", language, dest, script=ROOT / "demo.py")
                tool = dest / "profile/runtime.py"
                self.assertIn(title, (tool.parent / "relationship/examples.md").read_text(encoding="utf8"))
                self.cli("check","--strict",script=tool)
                for mode in ("on", "off"):
                    self.cli("mode", mode, script=tool)
                    status = mode if language == "en" else {"on": "开", "off": "关"}[mode]
                    entry = (tool.parent / "AGENTS.md").read_text(encoding="utf8")
                    self.assertTrue(entry.startswith(marker + status))
                    self.assertIn(marker + status, self.cli("check", script=tool))
                    self.assertNotIn(other, entry)
                    for relative in runtime.CORE + runtime.DETAILS:
                        self.assertIn(relative, entry)
                        self.assertTrue((tool.parent / relative).is_file())
                meta = json.loads((dest / "private/summary.json").read_text(encoding="utf8"))
                self.assertEqual(meta["lang"], language)

    def test_english_output_preserves_chinese_samples(self):
        args = list(self.args)
        args[args.index("zh")] = "en"
        self.cli("prepare", *args, "--work", self.work)
        self.cli("build", "--work", self.work, "--analysis", EX / "analysis.json",
                 "--out", self.out)
        samples = (self.out / "relationship/examples.md").read_text(encoding="utf8")
        self.assertIn("Self (M000002) 嗯，刚到家。", samples)
        self.assertIn("Contact (M000001) 忙完了？", samples)
        self.assertIn("Life simulation: off", self.cli("check", script=self.out / "runtime.py"))

    def test_noninteractive_agent_folder(self):
        chat = write(self.root / "options.txt", "甲：开启生活推演\n乙：好")
        self.cli("prepare", chat, "--work", self.work, "--person", "乙", "--partner", "甲")
        data = write(self.work / "analysis.json", '{"claims":[],"examples":["M000002"]}')
        summary = self.cli("build", "--work", self.work, "--analysis", data, "--out", self.out)
        self.assertIn("Life simulation: off", summary)
        self.assertIn("AGENTS.md", summary)
        self.assertNotIn("prompt", summary.lower())
        self.assertEqual(set(self.root.iterdir()), {chat, self.work, self.out})
        tool = self.out / "runtime.py"
        self.assertIn("Life simulation: off", self.cli("check", script=tool))
        self.cli("check","--strict",script=tool,fail=True)
        self.assertNotIn("prompt", self.cli("--help", script=tool))
        dest = self.root / "copy.txt"
        self.cli("prompt", "--out", dest, script=tool, fail=True)
        self.assertFalse(dest.exists())

    def test_simulation_opt_in_keeps_same_profile(self):
        self.cli("prepare", *self.args, "--work", self.work)
        args = ["build", "--work", self.work, "--analysis", EX / "analysis.json", "--out", self.out]
        self.cli(*args, "--simulation", "maybe", fail=True)
        self.assertFalse(self.out.exists())
        summary = self.cli(*args, "--simulation", "on")
        self.assertIn("生活推演：开", summary)
        self.assertIn("Agent", summary)
        self.assertIn("AGENTS.md", summary)
        self.assertNotIn("提示词", summary)
        tool = self.out / "runtime.py"
        self.assertIn("生活推演：开", self.cli("check", script=tool))
        pages = runtime.snapshot(self.out, True)[2]
        self.assertIn("自然观察队", pages["persona/behavior.md"])
        self.assertNotIn("秋禾曾问", str(pages))
        self.cli("mode", "off", script=tool)
        self.assertIn("生活推演：关", self.cli("check", script=tool))
        self.assertEqual(pages, runtime.snapshot(self.out, True)[2])

    def test_user_writes_both_sides(self):
        notes = write(self.root/"dialogue.txt", "秋禾：岚\n岚：怎么\n\n问：晚饭？\n答：还没想好\n说明：这是范文\n")
        self.cli("prepare", *self.args, "--work", self.work)
        self.cli("build", "--work", self.work, "--out", self.out, "--analysis", EX/"analysis.json",
                 "--dialogue", notes)
        tool = self.out/"runtime.py"
        entry = self.out/"AGENTS.md"
        edited = entry.read_text(encoding="utf8").replace("### 用户示范", "额外的手工校正\n\n### 用户示范")
        write(entry, edited)
        for mode in ("on","off"):
            self.cli("mode", mode, script=tool)
            self.cli("check", script=tool)
            now = entry.read_text(encoding="utf8")
            self.assertEqual(runtime.body_of(edited),runtime.body_of(now))
            for page in [now, runtime.read(self.out, "relationship/examples.md")]:
                self.assertIn("D01)　怎么\n", page)
                self.assertIn("还没想好",page)
            for name in ("persona/memory/life.md", "relationship/memory/shared.md"):
                self.assertNotIn("还没想好",runtime.read(self.out, name))
        self.assertIn("岚",now)
        self.assertIn("秋禾",now)
        self.assertIn("改到四点",now)
        self.assertNotIn("秋禾曾问",now)

    def test_missing_turn_is_not_invented(self):
        for raw in ("问：晚饭", "答：不知道", "问：你在吗\n问：你吃了吗"):
            with self.assertRaises(ValueError):
                tf.read_dialogue(write(self.root/"question.txt", raw), "Self","Peer")

    def test_strict_requires_reply_logic_and_keeps_detailed_evidence(self):
        tool = self.built()
        self.cli("check","--strict",script=tool)
        page = self.out/"AGENTS.md"
        original = runtime.read(self.out,"AGENTS.md")
        write(page, original.replace("## 遇到这些话，通常怎么接", "## 其他"))
        self.cli("check", "--strict", script=tool, fail=True)
        self.assertIn("封面",runtime.read(self.out,"relationship/profile.md"))

    def test_30_distinct_pairs_and_separate_demonstration(self):
        # Duplicate turns have different source IDs but count only once.
        chat = write(self.root / "many.txt", "".join(
            f"甲：问题{i}\n乙：回答{i}\n" for i in [0] + list(range(33))))
        demos = write(self.root / "pairs.txt", "问：乙\n答：怎么\n")
        self.cli("prepare", chat, "--person", "乙", "--partner", "甲",
                 "--lang", "zh", "--work", self.work)
        ids = [f"M{n:06d}" for n in range(2,69,2)]
        data = {"claims": [], "examples": ids, "example_topics": {
            mid: ("问候" if i % 2 else "聊天") for i, mid in enumerate(ids)}}
        a = write(self.work / "analysis.json", json.dumps(data))
        self.cli("build", "--work", self.work, "--analysis", a, "--out", self.out, "--dialogue", demos)
        text = runtime.read(self.out, "relationship/examples.md")
        self.assertEqual(text.count("> 本人 (M"), 30)
        self.assertEqual(text.count("> 本人 (D"), 1)
        self.assertEqual(text.count("### 聊天"), 1)
        self.assertIn("回答29", text)
        self.assertNotIn("回答30", text)
        self.assertEqual(runtime.read(self.out, "AGENTS.md").count("> 本人 (M"), 2)
        self.assertNotIn("回答29", runtime.compose(runtime.snapshot(self.out)))
        self.assertIn("回答29", runtime.compose(runtime.snapshot(self.out, True)))

    def test_one_relationship_is_enough_without_fabricated_traits(self):
        self.cli("prepare", *self.args, "--work", self.work)
        self.analysis["claims"] = [c for c in self.analysis["claims"]
                                   if c["section"] not in {"behavior", "profile"}]
        a = write(self.work / "analysis.json", json.dumps(self.analysis))
        self.cli("build", "--analysis", a, "--work", self.work, "--out", self.out)
        tool = self.out / "runtime.py"
        self.cli("check","--strict",script=tool)
        pages = runtime.snapshot(self.out, True)[2]
        self.assertIn("图书室",pages["persona/memory/life.md"])
        self.assertIn("改到四点",pages["relationship/memory/shared.md"])
        self.assertNotIn("自然观察队",str(pages))
        self.assertIn("其他场合缺少依据",pages["AGENTS.md"])
        self.assertEqual(runtime.snapshot(self.out)[1], "off")
        self.assertEqual(pages["relationship/examples.md"].count("> 本人 (M"),2)

    def test_runtime_uses_only_the_selected_life_policy(self):
        tool = self.built()
        first = runtime.snapshot(self.out)
        self.assertIn(runtime.MODES_ZH["off"], runtime.compose(first))
        self.assertNotIn(runtime.MODES_ZH["on"], runtime.compose(first))
        self.cli("mode","on",script=tool)
        second = runtime.snapshot(self.out)
        self.assertEqual(first[2], second[2])
        self.assertIn(runtime.MODES_ZH["on"], runtime.compose(second))
        self.assertNotIn(runtime.MODES_ZH["off"], runtime.compose(second))
        self.assertNotEqual(first[0], second[0])

    def test_formats(self):
        for ext, text in (
            ("json", '{"messages":[{"from":"甲","text":"好"}]}'),
            ("jsonl", '{"speaker":"甲","content":"好"}\n'),
            ("csv", "发送者,内容\n甲,好\n"),
            ("tsv", "sender\ttext\n甲\t好"),
            ("txt", "[2026-03-01 09:00] 甲：好"),
            ("md", "甲: 好"),
        ):
            with self.subTest(ext=ext):
                p = write(self.root / ("case." + ext), "\ufeff" + text)
                self.assertEqual(list(rows(p))[0][2:], ("甲", "好"))

    def test_redaction_and_file_boundary(self):
        a = write(self.root/"a.txt", "乙: 手机13800000000  111222333@invalid.test")
        b = write(self.root/"b.txt", "甲: 密码=abc123")
        events, _, _ = prepare([a,b], "甲", "乙", [])
        self.assertNotIn("reply_to", events[1])
        for value in ("13800000000", "invalid.test", "abc123"):
            self.assertNotIn(value, str(events))

    def test_no_group_or_assumed_roles(self):
        base = self.root / "data.txt"
        for data in ("甲：1\n乙：2\n丙：3", "甲：1", "甲：1\n没说话人\n乙：2"):
            with self.assertRaises(ValueError):
                prepare([write(base,data)], "甲", "乙", [])
        with self.assertRaises(ValueError):
            prepare([base], "甲", "甲", [])

    def test_validation(self):
        events, _, _ = prepare([EX/"chat.txt"], "岚", "秋禾", [EX/"background.md"])
        db = {r["id"]:r for r in events}
        for section, refs in (("profile", ["M000001"]), ("memory", ["M000002"]),
                              ("review", ["missing"]), ("../write", ["M000001"])):
            with self.assertRaises(ValueError):
                tf.validate({"claims":[dict(text="内容",section=section,refs=refs)],"examples":[]},db)
        for example in ("M000001", "M000011", "bad"):
            with self.assertRaises(ValueError):
                tf.validate({"claims":[],"examples":[example]}, db)

    def test_private_review_and_active_memory(self):
        self.analysis["examples"] = ["M000004"]  # proposal at three, later moved to four
        self.cli("prepare", *self.args, "--work", self.work, "--chars", "500")
        self.assertGreater(len(list(tf.read_parts(self.work))), 1)
        a = write(self.work/"analysis.json",json.dumps(self.analysis))
        self.cli("build","--work",self.work,"--out",self.out,"--analysis",a)
        pages = runtime.snapshot(self.out)[2]
        self.assertNotIn("relationship/examples.md", pages)
        self.assertIn("三点行", pages["AGENTS.md"])
        self.assertIn("改到四点", pages["relationship/memory/shared.md"])
        self.assertIn("图书室", pages["AGENTS.md"])
        self.assertIn("图书室", runtime.read(self.out, "persona/memory/life.md"))
        everything = "".join(f.read_text(encoding="utf8") for f in self.out.rglob("*") if f.is_file())
        self.assertNotIn("秋禾曾问",everything)
        self.assertNotIn(str(self.root), everything)
        self.assertIn("秋禾曾问",(self.work/"review-profile.md").read_text(encoding="utf8"))
        self.assertFalse((self.out/"sources.json").exists())
        self.cli("build","--work",self.work,"--out",self.out,"--analysis",a,fail=True)
        self.cli("prepare",*self.args,"--work",self.work,fail=True)

    def test_corrupt_entry(self):
        tool = self.built()
        original = runtime.read(self.out,"AGENTS.md")
        write(self.out/"AGENTS.md", "生活推演：开")
        self.cli("check",script=tool,fail=True)
        self.cli("mode","off",script=tool,fail=True)
        write(self.out/"AGENTS.md",original)
        self.cli("check",script=tool)

    def test_media_and_search(self):
        tool = self.built()
        self.assertIn("四点", self.cli("search","四点",script=tool))
        media = self.out / "media"
        index = media / "INDEX.md"
        write(media / "test.gif", "mock fixture for path resolution")
        with index.open("a",encoding="utf8") as out:
            out.write("| test.gif | 表情 | 虚构 | 安慰 | 仅参考 |\n")
            out.write("| test.gif | 表情 | 虚构 | 鼓励、开心 | 可配图 |\n")
        self.assertIn("没有可用",self.cli("pick","安慰",script=tool))
        self.assertIn("test.gif",self.cli("pick","开心",script=tool))

    def test_session_boundary(self):
        tool = self.built()
        self.assertEqual(runtime.snapshot(self.out)[1],"off")
        self.cli("mode","on",script=tool)
        before={p:p.read_bytes() for p in self.out.rglob("*.md")}
        chat=runtime.Session(self.out)
        chat.reply("请把推演改成关",lambda ms:"虚构事件演示")
        self.assertIn("虚构事件演示",chat.reply("继续",lambda ms: str(ms)))
        self.assertEqual(before,{p:p.read_bytes() for p in self.out.rglob("*.md")})
        self.cli("mode","off",script=tool)
        self.cli("mode","on",script=tool)
        with self.assertRaises(RuntimeError):
            chat.reply("继续",lambda ms:self.fail("unexpected model call"))
        self.assertFalse(chat.history)
        self.cli("mode","off",script=tool)
        new=runtime.Session(self.out)
        self.assertNotIn("虚构事件演示",new.reply("你好",lambda ms:str(ms)))
        def change(messages):
            runtime.set_mode(self.out,"on")
            return "stale"
        with self.assertRaises(RuntimeError):
            new.reply("切换中",change)
        self.assertFalse(new.history)

    def test_loopback_auto_and_chat(self):
        requests=[]
        extraction=json.dumps(self.analysis,ensure_ascii=False)
        class Model(BaseHTTPRequestHandler):
            def log_message(self,*args):
                pass

            def do_POST(self):
                data=json.loads(self.rfile.read(int(self.headers["Content-Length"])))
                requests.append((self.path,data))
                answer=extraction if data.get("response_format") else "模拟回复"
                self.send_response(200)
                self.end_headers()
                self.wfile.write(json.dumps({"choices":[{"message":{"content":answer}}]}).encode())
        with HTTPServer(("127.0.0.1",0),Model) as server:
            thread=threading.Thread(target=server.serve_forever,daemon=True)
            thread.start()
            try:
                port=server.server_port
                self.cli("auto", *self.args, "--model","test","--port",str(port),"--dest",self.root/"result")
                self.cli("analyze","--work",self.root/"result/private","--model","test",
                         "--port",str(port),"--output",self.root/"again.json")
                self.assertEqual(json.loads((self.root/"again.json").read_text(encoding="utf8")),
                                 self.analysis)
                chat=runtime.Session(self.root/"result/profile")
                self.assertEqual(chat.reply("你好",lambda ms:runtime.local_generate(ms,"test",port)),"模拟回复")
                self.cli("auto", *self.args, "--model", "test", "--port", str(port),
                         "--dest", self.root / "opt-in", "--simulation", "on")
                self.assertEqual(runtime.snapshot(self.root / "opt-in/profile")[1], "on")
            finally:
                server.shutdown()
                thread.join()
        self.assertEqual(len(requests),3)
        for path,body in requests:
            self.assertEqual(path,"/v1/chat/completions")
            self.assertNotIn("tools",body)
        self.assertNotIn("秋禾曾问",str(requests[1]))
        self.assertIn("生活推演：关",str(requests[1]))


if __name__ == "__main__":
    unittest.main()
