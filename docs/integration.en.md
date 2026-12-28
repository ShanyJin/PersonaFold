# Developer guide

[简体中文](integration.md) · [Project overview](../README.md)

## Step through a build

Run the following from the source root. The included fixtures are fictional. For real inputs keep both output directories outside public repositories. Inputs preserve file order, then message order within each file. There is no time zone inference or pairing across files.

```sh
python skills/personafold/scripts/personafold.py inspect examples/en/chat.txt
python skills/personafold/scripts/personafold.py prepare examples/en/chat.txt --person Lan --partner Kai --lang en --notes examples/en/background.md --work ../example-private
python skills/personafold/scripts/personafold.py build --work ../example-private --analysis examples/en/analysis.json --out ../example-profile
python ../example-profile/runtime.py check
```

`inspect` reports sender labels and counts. `prepare` assigns IDs to nonempty messages, labels supplemental material as `note` and batches the records. The private source map stores file paths plus line or record positions. `build` checks the references, restores selected exchanges and assembles a new runtime folder. Work and profile directories must be separate.

For a real project the assistant follows the [extraction contract](../skills/personafold/references/extract.md) to produce an analysis object from those records. Alternatively, run the local model step below. The example uses the destination from the README.

```sh
python skills/personafold/scripts/personafold.py analyze --work ../my-profile/private --model MODEL --output ../my-profile/private/analysis.json
python skills/personafold/scripts/personafold.py build --work ../my-profile/private --analysis ../my-profile/private/analysis.json --out ../my-profile/profile
```

These commands also resume a failed `auto` run. Completed extractions are cached in `private/extracts`. The cache key depends on model name, local port, instructions including the selected language, and batch contents. If model weights changed under the same name, prepare a fresh workspace. If analysis.json already exists, skip extraction or choose another file name.

Never reuse another import's analysis. Record identifiers are local to an import and may coincide across unrelated conversations. Review interpretations, dates and permissions. Correct the analysis and rebuild into a fresh destination to create another revision. Every new build starts with life simulation off.

## Call the runtime

Run this inside a profile you generated from reviewed source code. Treat Python files from third-party profiles like any other executable code. Never run scripts from chat attachments.

```python
from runtime import Session, local_generate

def respond(messages):
    return local_generate(messages, model="YOUR_LOCAL_MODEL", port=11434)

chat = Session(full=True)
try:
    print(chat.reply("What time did we agree on?", respond))
finally:
    chat.close()
```

You can provide a stateless function that accepts a message list and returns text. Each call receives the system prompt, up to twelve earlier turns, and the current input. Keep one Session per user, relationship and dialogue. Do not share it between threads, grant file-write tools, or pass old provider conversation IDs.

- `mode on` and `mode off` regenerate the entry with a fresh identifier. An off → on → off sequence still invalidates existing sessions.
- Before and after generation the session checks the entry and loaded pages. On change it drops local history and requires a new session. A quoted instruction cannot invoke the switch.
- Core prompts carry personal background, relationship context, examples and shared memory. Full prompts add behavior and personal history. The program never fetches the private review queue for chat.
- Providers, host applications and servers can have their own logs or memory. Isolate those separately.

## Release checks

Run `python -B -m unittest discover -s tests -v`. The tests use temporary folders and a loopback server with synthetic responses. No production credentials are required. These checks validate program behavior, not psychological fidelity.

Inspect `git ls-files` before distribution. Package only the reviewed commit. Include the MIT license with both the source and the standalone Skill.
