# PersonaFold

**English** · [简体中文](README.zh-CN.md)　|　[Design](docs/design.en.md) · [Run the demo](#run-the-demo) · [Use the Skill](#use-the-skill) · [Local models](#run-with-a-local-model)

**Give an AI ten years of messages between you and one person. Has it learned what they're like, or what they're like with you?**

Imagine someone who lights up a room full of friends and usually sends their partner just a few words. If you're trying to recreate how they talk to their partner, should you keep what you know about their warmth with friends?

PersonaFold keeps **the warmth and the circumstances in which it appears**. Calling the person cold erases a side of them. Giving their partner the same exuberant welcome they give their friends erases something about the relationship.

PersonaFold is an open-source Agent Skill for building AI personas from two-person chat history and optional notes. Two layers of portable Markdown describe **the person across settings** and **the way these two people relate**. The current exchange gives the model a reason to draw on one side of the person or another.

`Python 3.10+` · `Standard library` · `English & Chinese` · [MIT license](LICENSE)

## What makes PersonaFold different

### 1. Keep the person and the relationship in view at the same time

We model one side of a two-way relationship. In our example, the AI speaks as Lan in a conversation with her partner, Kai. Both speakers matter, for different reasons. When Kai asks, “Are you avoiding me?”, we learn what Kai is wondering. The question alone tells us very little about Lan's motives.

| Layer | What we want to learn | What we know about Lan |
| --- | --- | --- |
| Person · `persona/` | What matters to this person? What choices have they made? How do they act in different settings? | Lan loves bird guides and once indexed them for a library. She often introduces newcomers to birds at her nature club. |
| Relationship · `relationship/` | How does this person respond to this particular contact? What have they shared, agreed to, or changed their minds about? | Lan gives Kai brief confirmations. When Kai finds the book she's been looking for, she asks several questions in a row. |

Each layer has its own history. Indexing books belongs to Lan's past. Moving a Sunday meeting from three to four belongs to Lan and Kai. With permission, the first detail can travel to a different relationship. The second stays with this pair.

### 2. Leave room for the exception

> **Kai**　Done for the day?
>
> **Lan**　Yep. Just got home.
>
> **Kai**　Found that bird guide you've been looking for!
>
> **Lan**　Wait, really?! The blue cover? Send me a picture!

Turn the first exchange into a rule like “Always answer in five words or fewer,” and the profile forbids the very reply that may feel most like Lan.

**Describe habits. Enforce boundaries.** “Lan usually keeps routine confirmations short” leaves room for an excited reply. “Never invent a shared memory” holds in every situation.

There is no personality switch, mood score, or one-in-ten chance of warmth. The model sees both layers together. The third input is what just happened in the conversation. **Sometimes the reason a person suddenly sounds different is the message you just sent.**

The [fictional example](examples/en/chat.txt) makes an important distinction. The [background notes](examples/en/background.md) tell us how Lan talks to newcomers. [Her own replies to Kai](examples/en/analysis.json) show that excitement can surface in this relationship too. Without the second piece of evidence, that reaction would be a possibility, not an established pattern between them.

### 3. Separate the freedom to respond from permission to invent a life

Lan can always say “Send me a picture!” If she adds “I was in that shop looking for it this morning,” she has made a claim about something outside this conversation.

- **Life simulation off, by default.** Lan can say something new, surprise Kai with her enthusiasm, or reason through a hypothetical choice. Without evidence, her morning remains unknown.
- **Life simulation on.** Lan may improvise an ordinary detail about her own day. It lasts only within this simulation. It cannot establish what the real person did or become an automatic update to the archive.

The same profile supports both uses. The maintainer controls the permission. The model chooses how to respond in the moment. Neither mode needs a system that schedules emotional changes.

### 4. Let the profile travel across models

**One entry point, two core directories.** `AGENTS.md` sets boundaries and reading order. `persona/` and `relationship/` hold editable records. Optional media lives separately. A new model can start with the same evidence.

- **Enough context for the first reply.** The default prompt includes personal background, the relationship, dialogue samples and shared memory. A sample proposing three o'clock travels with the later confirmation of four.
- **More detail when needed.** A file-aware assistant can read cross-context behavior and personal history on demand. On a text-only host, `prompt --full` includes all six pages. Test each model separately. A portable profile cannot guarantee identical behavior.
- **An evidence trail.** The model proposes observations and selects reply IDs. Python retrieves both sides from normalized, partially masked records. Items marked `review` stay out of chat. The runtime never uses its own replies to extend the real person's biography.

Read [the design rationale and controlled conversation tests](docs/design.en.md) to explore what changes when you vary only the contact or the situation.

These are engineering choices. A transcript cannot establish a person's entire inner life, and simulating a day provides no evidence of consciousness.

## Run the demo

From the repository root, with Python 3.10 or newer:

```sh
python demo.py
python demo-en/profile/runtime.py check
python demo-en/profile/runtime.py prompt
```

The demo runs offline with prepared claims. It exercises import, validation, profile generation and prompt assembly. You do not need a model, account or API key. For the Chinese example, use `python demo.py --lang zh`. To rerun without overwriting a demo, choose another destination, for example `python demo.py second-run`.

**Three things to look for**

1. Open `demo-en/profile/relationship/examples.md`. Lan's short answer and her burst of enthusiasm both survive.
2. In `relationship/memory.md`, Sunday at **4** supersedes the earlier proposal of **3**. There is no evidence the meeting happened.
3. In `demo-en/private/review-profile.md`, Kai's question about being avoided stays a question. It does not become a trait in the simulated person.

## Use the Skill

Choose this path if your AI assistant can read local files, run Python and follow Agent Skills instructions.

1. Copy the entire [skills/personafold](skills/personafold) folder into your assistant's skills directory. If you downloaded the standalone Skill ZIP, extract its `personafold` folder instead. An example Codex installation is `~/.codex/skills/personafold/SKILL.md`.
2. Open a new session. Supply only the authorized files. If your host does not discover skills automatically, point it to [SKILL.md](skills/personafold/SKILL.md) and ask it to follow that workflow.
3. Identify the person to simulate and the other speaker. You can use a request like this.

> Use $personafold on the attached chat and notes. Model Lan in conversations with Kai. Both participants have approved this private use. Check the speakers, keep uncertain interpretations in review, generate an English profile and leave life simulation off.

The assistant interprets the messages, selects evidence and prepares the analysis. The scripts check the references and assemble the files. **A cloud assistant can see the material you give it.** If that is unsuitable, keep private files off the service and use a local model.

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

The model follows an [extraction contract](skills/personafold/references/extract.md). The program checks the shape of each claim, whether its IDs exist, and a few important attribution rules. For example, a partner's words alone cannot establish a personal trait. A shared event needs evidence from both speakers or a note. A dialogue example must select the modeled speaker's reply immediately after the other speaker in the same file.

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
| Chat through a local model | `python runtime.py chat --model MODEL` |
| Allow fictional everyday details | `python runtime.py mode on` |
| Return to grounded conversation | `python runtime.py mode off` |
| Search the six profile pages | `python runtime.py search guide` |
| Find an eligible sticker path without sending it | `python runtime.py pick happy` |

For a file-aware assistant, open only the reviewed `profile/` directory with read-only access and point it to `AGENTS.md`. For a plain chat interface, paste the exported prompt into its persona or system field. A third-party host cannot see local changes automatically. Re-export and start a new chat after changing the mode.

### What the switch actually controls

| Situation | Off · default | On · optional |
| --- | --- | --- |
| Kai sends good news | Lan can react with surprise and excitement | The same reaction is possible |
| Kai asks what Lan did this morning and the archive is silent | Acknowledge the gap | Lan may improvise a personal detail for this simulation |
| Kai asks whether a fictional event happened in real life | Use verified records only | Distinguish the invented detail from the record |
| Shared history and profile updates | No invented shared past or automatic write-back | Same boundaries |

The bundled session checks the active entry and loaded pages before and after generation. Changing the switch invalidates the previous session, even if you switch back. The runtime sends at most 12 earlier turns, exposes no write tools to the model and does not save chat history. External hosts need their own memory isolation. Prompt rules cannot guarantee factual accuracy.

## Privacy, testing and contributions

- Use only materials approved for this purpose. The importer attempts limited masking of obvious identifiers and marked credentials. Names, places, indirect identifiers and sensitive details can remain.
- Both output directories and exported prompts are private. Share a clean project archive. Never publish a participant's profile, chat history, source map or local logs as part of a bug report.
- For long transcripts, review cross-batch contradictions. The local path caches validated batches and removes identical observations at rendering time. It cannot reliably resolve every paraphrase, omission or change of plan.
- Use synthetic examples in contributions. Run `python -B -m unittest discover -s tests -v`. The tests exercise import, attribution, review separation, mode isolation and a loopback model stub. They do not measure fidelity to a real person.

[Developer guide](docs/integration.en.md) · [Design notes](docs/design.en.md) · [Skill instructions](skills/personafold/SKILL.md)

The [MIT license](LICENSE) covers the project code and documentation. Permission to use someone's conversations, images, or voice is separate.
