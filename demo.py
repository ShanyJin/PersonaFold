"""Run an offline demo with synthetic dialogue and a prepared extraction."""
import argparse
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parent
TOOL = ROOT / "skills/personafold/scripts/personafold.py"


def run(*args):
    subprocess.run([sys.executable, "-B", *args], check=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--lang", choices=["en", "zh"], default="en")
    parser.add_argument("destination", type=Path, nargs="?")
    args = parser.parse_args()
    zh = args.lang == "zh"
    examples = ROOT / ("examples" if zh else "examples/en")
    person, partner = ("岚", "秋禾") if zh else ("Lan", "Kai")
    directory = (args.destination or Path("demo-zh" if zh else "demo-en")).resolve()
    if directory.exists():
        raise SystemExit("请选择新的演示目录。" if zh else "Choose a new output directory.")
    work, output = directory / "private", directory / "profile"
    run(TOOL, "prepare", examples / "chat.txt", "--person", person, "--partner", partner,
        "--lang", args.lang, "--notes", examples / "background.md", "--work", work)
    run(TOOL, "build", "--work", work, "--analysis", examples / "analysis.json", "--out", output)
    run(output / "runtime.py", "check")
    print("演示采用虚构对话和预填提取结果。复核单留在私人目录。" if zh else
          "Synthetic dialogue and prepared claims. Keep the review folder private.")
    print((output / "relationship/profile.md").read_text(encoding="utf8"))


if __name__ == "__main__":
    main()
