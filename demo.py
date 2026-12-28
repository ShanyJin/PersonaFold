"""Reproducible synthetic demo. Does not contact a model or install anything."""
from pathlib import Path
import argparse
import subprocess
import sys

ROOT = Path(__file__).resolve().parent
TOOL = ROOT / "skills/twofold-persona/scripts/twofold.py"
EXAMPLES = ROOT / "examples"


def run(*args):
    subprocess.run([sys.executable, "-B", *args], check=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("destination", type=Path, nargs="?", default=Path("demo-output"))
    directory = parser.parse_args().destination.resolve()
    if directory.exists():
        raise SystemExit("请选择不存在的演示目录，避免覆盖已有数据。")
    work, output = directory / "private", directory / "profile"
    run(TOOL, "prepare", EXAMPLES / "chat.txt", "--person", "岚", "--partner", "秋禾",
        "--notes", EXAMPLES / "background.md", "--work", work)
    run(TOOL, "build", "--work", work, "--analysis", EXAMPLES / "analysis.json", "--out", output)
    run(output / "runtime.py", "check")
    print("演示采用虚构数据和预填提取结果。工作目录和复核单不用交给聊天模型。")
    print((output / "relationship/profile.md").read_text(encoding="utf8"))


if __name__ == "__main__":
    main()
