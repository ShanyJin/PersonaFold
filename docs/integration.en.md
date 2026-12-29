# User and developer guide

[简体中文](integration.md) · [Project overview](../README.md)

## Try the demo

Run `python demo.py` from the repository root or use `python demo.py --lang zh` for Chinese. The demo uses fictional messages and a prepared analysis. It needs no model or API key. Pick another destination for a second run, such as `python demo.py second-run`.

## Let the assistant configure the profile

The assistant asks about any outstanding choices in one turn. Defaults are a folder with life simulation off and no extra prompt. A requested prompt is compact unless you ask for full. If the host cannot pause, the assistant reports the choices at handoff. Profiles can be in English or Chinese. Quotes retain their original language.

Ask the assistant managing the profile to change the mode or export a new prompt. In-character messages cannot change settings. Start a fresh chat after a switch and replace any old prompt copies. The commands below are for direct use and integrations.

Both `build` and `auto` accept `--simulation off` (default) or `--simulation on`. Enable only on an explicit request for fictional daily details. Either mode allows natural reactions and forbids inventing a shared past.

## Privacy

- Use only materials approved for this purpose. The importer attempts limited masking of obvious identifiers and marked credentials. Names, places, indirect identifiers and sensitive details can remain.
- Both output directories and exported prompts are private. Share a clean project archive. Never publish a participant's profile, chat history, source map or local logs as part of a bug report.
- For long transcripts, review cross-batch contradictions. The local path caches validated batches and removes identical observations at rendering time. It cannot reliably resolve every paraphrase, omission or change of plan.

## Run with a local model

Use this path for unattended extraction without a Skill host. You supply an existing local model server at `127.0.0.1` that accepts `POST /v1/chat/completions` and JSON object output. Replace `MODEL` with its model ID. The default port is 11434.

```sh
python skills/personafold/scripts/personafold.py inspect ../chat.txt
python skills/personafold/scripts/personafold.py auto ../chat.txt --person Lan --partner Kai --notes ../notes.md --lang en --dest ../my-profile --model MODEL
```

- Omit `--notes ../notes.md` if there are no notes. Repeat `--notes` for more files.
- Match the sender labels exactly. `--person` is the speaker to simulate. `--partner` is the other person in this conversation.
- Choose `--lang en` or `--lang zh` during `prepare` or `auto`. English is the default. Extracted descriptions and generated profile instructions follow this setting. Dialogue samples retain their original language.
- `--port` changes the local port. `--chars` sets the batch size in characters, including normalized metadata. Default 12,000, minimum 500.
- Pick a new private destination for each relationship. The tool refuses to overwrite an existing destination. It downloads no models and does not fall back to a cloud API. Check whether your local server itself forwards requests or retains logs.

### Supported input

For TXT and Markdown, use one UTF-8 message per line. The timestamp is optional.

```text
[2026-05-04 09:10] Kai: They have an event at 3. How about 4 instead?
[2026-05-04 09:12] Lan: Sure, Sunday at 4.
```

| Format | Expected shape |
| --- | --- |
| TXT, Markdown | `Name: message` or `Name：message`, optionally preceded by a date or time |
| CSV, TSV | Header row with `sender`, `text` and optional `time` |
| JSON | Array of message objects, or an object with a `messages` array |
| JSONL | One message object per line |
| Supplemental notes | TXT or Markdown, one observation per line, passed separately via `--notes` |

```json
{"sender":"Lan","text":"Sure, Sunday at 4.","time":"2026-05-04 09:12"}
```

Give the importer one or more files in order, or a dedicated transcript directory. It does not infer chronology from time zones. Unexpected speakers stop the import. Split group conversations first. Convert native chat databases, screenshots and audio to attributable records before importing. The current pipeline processes text.

## From messages to Markdown

```text
Authorized messages + notes
           │
       prepare ──── numbered batches + private source map
           │
    Skill or local model ──── claims + selected reply IDs
           │
         build ──── disputed observations → private review
           │
        profile/ ── file-aware AI / exported prompt / local chat
```

The model follows an [extraction contract](../skills/personafold/references/extract.md). The program checks the shape of each claim, whether its IDs exist, and a few important attribution rules. For example, a partner's words alone cannot establish a personal trait. A shared event needs evidence from both speakers or a note. A dialogue example must select the modeled speaker's reply immediately after the other speaker in the same file.

A valid citation can still support a bad interpretation. Review the original messages, especially where irony, missing context, renamed contacts or conflicting dates could change the meaning.

### The output

```text
my-profile/
├── private/                   Keep away from the chat runtime
│   ├── sources.json           ID → local file and line or record number
│   ├── batches/               Normalized messages
│   ├── extracts/              Local model checkpoints, when used
│   ├── analysis.json          Claims and example selections
│   └── review-profile.md      Uncertainty and review checklist
└── profile/                   Private, portable runtime folder
    ├── AGENTS.md              Active simulation policy and file guide
    ├── persona/
    │   ├── profile.md         Background, preferences and choices
    │   ├── behavior.md        Observed behavior in other settings
    │   └── experiences.md     Personal history
    ├── relationship/
    │   ├── profile.md         How these two people interact
    │   ├── examples.md        Selected dialogue pairs
    │   └── memory.md          Shared events, plans and corrections
    ├── media/INDEX.md         Optional registry for approved assets
    └── runtime.py             Standalone standard-library runtime
```

For a new contact, build a separate folder. Reuse personal information only where permission covers that use. Keep each relationship's private material isolated.

## Use the profile with another AI

After review, open a terminal in the generated `profile/` directory.

| Goal | Command |
| --- | --- |
| Check the current policy and files | `python runtime.py check` |
| Export the four core pages as a system prompt | `python runtime.py prompt` |
| Include behavior across settings and personal history | `python runtime.py prompt --full` |
| Save a new file outside the profile, optionally with `--full` | `python runtime.py prompt --out ../prompt.txt` |
| Chat through a local model | `python runtime.py chat --model MODEL` |
| Allow fictional everyday details | `python runtime.py mode on` |
| Return to grounded conversation | `python runtime.py mode off` |
| Search the six profile pages | `python runtime.py search guide` |
| Find an eligible sticker path without sending it | `python runtime.py pick happy` |

For a file-aware assistant, open only the reviewed `profile/` directory with read-only access and point it to `AGENTS.md`. For a plain chat interface, paste the exported prompt into its persona or system field. A third-party host cannot see local changes automatically. Re-export and start a new chat after changing the mode.

## Step through a build

Run the following from the source root. The included fixtures are fictional. For real inputs keep both output directories outside public repositories. Inputs preserve file order, then message order within each file. There is no time zone inference or pairing across files.

```sh
python skills/personafold/scripts/personafold.py inspect examples/en/chat.txt
python skills/personafold/scripts/personafold.py prepare examples/en/chat.txt --person Lan --partner Kai --lang en --notes examples/en/background.md --work ../example-private
python skills/personafold/scripts/personafold.py build --work ../example-private --analysis examples/en/analysis.json --out ../example-profile
python ../example-profile/runtime.py check
```

`inspect` reports sender labels and counts. `prepare` assigns IDs to nonempty messages, labels supplemental material as `note` and batches the records. The private source map stores file paths plus line or record positions. `build` checks the references, restores selected exchanges and assembles a new runtime folder. Work and profile directories must be separate.

For a real project the assistant follows the [extraction contract](../skills/personafold/references/extract.md) to produce an analysis object from those records. Alternatively, run the local model step below. The example uses the destination above.

```sh
python skills/personafold/scripts/personafold.py analyze --work ../my-profile/private --model MODEL --output ../my-profile/private/analysis.json
python skills/personafold/scripts/personafold.py build --work ../my-profile/private --analysis ../my-profile/private/analysis.json --out ../my-profile/profile
```

These commands also resume a failed `auto` run. Completed extractions are cached in `private/extracts`. The cache key depends on model name, local port, instructions including the selected language, and batch contents. If model weights changed under the same name, prepare a fresh workspace. If analysis.json already exists, skip extraction or choose another file name.

Never reuse another import's analysis. Record identifiers are local to an import and may coincide across unrelated conversations. Review interpretations, dates and permissions. Correct the analysis and rebuild into a fresh destination to create another revision. New builds default to life simulation off.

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
