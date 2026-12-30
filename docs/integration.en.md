# User and developer guide

[简体中文](integration.md) · [Project overview](../README.md)

## Try the demo

Run `python demo.py` from the repository root or use `python demo.py --lang zh` for Chinese. The demo uses fictional messages and a prepared analysis. It needs no model or API key. Pick another destination for a second run, such as `python demo.py second-run`.

## Use an agent tool

Install [PersonaFold](../skills/personafold) in an agent tool with local read/write access and Python 3.10 or newer. Give it the authorized conversation and identify both speakers. Profiles can be in English or Chinese. Quotes retain their original language.

Life simulation is the only optional setting. The agent asks once unless you already specified it. If the agent cannot pause, it leaves simulation off and mentions the setting afterward. Ask the setup agent to switch modes and start a fresh chat. In-character messages cannot change settings.

The following commands are for development and integration.

Both `build` and `auto` accept `--simulation off` (default) or `--simulation on`. Enable only on an explicit request for fictional daily details. Either mode allows natural reactions and forbids inventing a shared past.

### Limited evidence and everyday questions

Keep one folder layout. Put independent biographical facts and personal recollections in the person layer. Keep reactions known only within this pair in the relationship layer. When other settings are unknown, leave them unknown. A single anecdote is optional. Never require access to a third party's conversation.

Test a casual check-in, a factual follow-up about a specific place and time and a hypothetical day off. In grounded mode, the agent may respond to the present exchange, acknowledge unknown facts and discuss possibilities. Fiction never supplies evidence for a real-world check, even when life simulation is on.

### Two-sided user examples

Supply Q and A lines with an optional Note in a private UTF-8 file and pass `--dialogue FILE` during build. Set `--aliases SELF CONTACT` for display names. D examples are separate from historical M records and never become shared memories. Use `python runtime.py check --strict` to distinguish drafts from structurally complete entries. See the [entry requirements](../skills/personafold/SKILL.md).

## Privacy

- Use only materials approved for this purpose. The importer attempts limited masking of obvious identifiers and marked credentials. Names, places, indirect identifiers and sensitive details can remain.
- Both output directories are private. Share a clean project archive. Never publish a participant's profile, chat history, source map or local logs as part of a bug report.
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
        profile/ ── Agent starts at AGENTS.md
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
    │   └── memory/life.md     Personal history
    ├── relationship/
    │   ├── profile.md         How these two people interact
    │   ├── examples.md        Selected dialogue pairs
    │   └── memory/shared.md          Shared events, plans and corrections
    ├── media/INDEX.md         Optional registry for approved assets
    └── runtime.py             Standalone standard-library runtime
```

For a new contact, build a separate folder. Reuse personal information only where permission covers that use. Keep each relationship's private material isolated.

## Open the folder in another agent

Give the new agent read-only access to the entire reviewed `profile/` folder and point it to `AGENTS.md`. Keep source records and review notes in the private workspace.

### Developer commands

Run these from the generated `profile/` directory.

| Goal | Command |
| --- | --- |
| Check the current policy and files | `python runtime.py check` |
| Test a session with a local model | `python runtime.py chat --model MODEL` |
| Allow fictional everyday details | `python runtime.py mode on` |
| Return to grounded conversation | `python runtime.py mode off` |
| Search the six profile pages | `python runtime.py search guide` |
| Find an eligible sticker path without sending it | `python runtime.py pick happy` |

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

chat = Session()
try:
    print(chat.reply("What time did we agree on?", respond))
finally:
    chat.close()
```

You can provide a stateless function that accepts a message list and returns text. Each call receives the system prompt, up to twelve earlier turns, and the current input. Keep one Session per user, relationship and dialogue. Do not share it between threads, grant file-write tools, or pass old provider conversation IDs.

- `mode on` and `mode off` regenerate the entry with a fresh identifier. An off → on → off sequence still invalidates existing sessions.
- Before and after generation the session checks the entry and loaded pages. On change it drops local history and requires a new session. A quoted instruction cannot invoke the switch.
- Local test sessions use the entry, personal background, relationship context and shared memory. Detailed examples are available separately. The program never fetches the private review queue or the original chat archive.
- Providers, host applications and servers can have their own logs or memory. Isolate those separately.

## Release checks

Run `python -B -m unittest discover -s tests -v`. The tests use temporary folders and a loopback server with synthetic responses. No production credentials are required. These checks validate program behavior, not psychological fidelity.

Inspect `git ls-files` before distribution. Package only the reviewed commit. Include the MIT license with both the source and the standalone Skill.
