# PersonaFold

English · [简体中文](README.zh-CN.md)　|　[Getting started](#getting-started) · [Integration guide](docs/integration.en.md) · [Design notes](docs/design.en.md) · [MIT](LICENSE)

**Use PersonaFold in an agent tool that can read and write local files and run Python 3.10 or later.**

This open-source Agent Skill turns a two-person chat and optional notes into a Markdown profile. It helps an agent simulate how one person talks to the other. When you change agents, take the whole folder with you.

## Which version of me would I give an AI?

I started this project for a friend. Somewhere along the way I wondered what I'd do if I wanted to make a copy of myself.

A few friends come to me when they have a problem. I'm usually happy to help them figure out what to do. With another friend, facing the very same problem, all I might want is to hear them say, “It's okay. I've got you.”

How would I explain to an AI what kind of person I am?

Eventually I realized how much I was asking of a chat history. What I had in front of me was a record of how two people got along. I could start there, with just that one relationship.

I still wanted to keep those other sides of me. Say I'm home sick and one of the friends who usually comes to me for advice checks in. I might find myself asking, “Could you stay on the phone with me for a bit?”

If I turn everything I've done in the past into a rule, I might just trap myself there.

## One relationship, two layers

I keep two sets of notes, each with its own memories.

- **The person** lives in `persona/`. What matters to me, what I've lived through and which sides of me come out around different people.
- **The relationship** lives in `relationship/`. What we call each other, how we pick up on each other's cues, what we've done together and what we've only made plans to do.

**The first layer holds the possibilities. The second describes how they usually play out between us.**

So I'd write “I rarely ask this friend for help.” Whether I ask today depends on what's going on between us. There's no timer telling the model when to change moods.

## Should the persona get to imagine a day of its own?

I left life simulation off for my friend. I wanted us to be able to leave some things unknown.

You get to choose. With simulation off, the persona can still be delighted or hurt by something you just said. Turn it on and it can also imagine how its day went. The runtime keeps those details in the current conversation and never writes them back to the person's profile. Both modes tell the model to leave gaps in your shared history alone.

## Getting started

To preview the files, run `python demo.py` from the repository root. The demo uses fictional messages and a prepared analysis. It works offline without a model. To use your own material, start here.

### 1. Gather the conversation

Get permission from both people. Keep the files in a private folder outside any public repository. Remove unnecessary names, account details, contact information and private details about other people. If you use a cloud agent, its provider receives the material you give it.

Keep both sides of the conversation in order, with the original wording and timestamps where possible. Include ordinary stretches of conversation. A single “sure” could mean agreement, impatience or an invitation to keep talking. The turns around it often tell you which.

The simplest input is a UTF-8 text file with one `Name: message` per line. Use a consistent name for each speaker. Markdown, CSV, TSV, JSON and JSONL also work. Separate the pair's conversation from group chats first. Convert screenshots, voice messages and native chat databases to text with clear speaker labels.

[Sample chat](examples/en/chat.txt) · [Supported formats](docs/integration.en.md#supported-input)

### 2. Write a short biography with concrete details

A chat alone is enough to start. If you know the person well, add a separate `bio.md` file with one observation per line. **The more reliable detail you can give across a range of situations, the easier it usually is for the agent to capture the person.** Pay particular attention to things that matter to them but rarely come up in this chat.

Use these questions as a starting point. Leave gaps where you're unsure. Add dates when you can and distinguish what the person told you, what you saw yourself and what you suspect.

| Topic | What to write about |
| --- | --- |
| Life today | What occupies their time? Which details in the old messages have changed? |
| Formative experiences | What decisions shaped their life? How did they talk about those decisions later? |
| Priorities | When two things compete for their time, what do they choose? What would they turn down? |
| Other settings | When did you see a different side of them around friends, family or coworkers? |
| This relationship | How did the two people meet? What do they call each other now? Which plans actually happened? |
| How they reply | When is one word enough? When do they ask a question, offer comfort or step in to help? What changes that pattern? |

You don't need to collect anyone else's conversations. If you only know how they act with you, start there. Here's a [short set of background notes](examples/en/background.md).

You can also write **both sides of a sample exchange**. Use the speakers' names or label the lines `Q` and `A`. Add a `Note` if you want to explain the reply. Put these in a separate `dialogue.txt` file or give them directly to the setup agent. It keeps your demonstrations separate from historical messages.

### 3. Install the Skill and give the agent your files

1. [Download the project ZIP](https://github.com/ShanyJin/PersonaFold/archive/refs/heads/main.zip) and extract it. Copy the entire [skills/personafold](skills/personafold) folder into your agent's skills directory. In Codex, you should now have `~/.codex/skills/personafold/SKILL.md`.
2. Open a new session in an agent tool that supports Skills. Attach the chat, biography and any demonstrations, or give the agent their local paths. Keep private material outside the Skill directory.
3. Use the exact speaker names from your chat. Adjust the filenames below and leave out any files you don't have.

> Use $personafold with chat.txt, bio.md and dialogue.txt to build an English profile of how Lan talks to Kai. Lan is the person replying. Kai is the conversation partner. Both have agreed to this use of their material. Flag anything uncertain for me to check and put the profile in a new folder called profile.

The agent asks whether to enable life simulation. It may also ask for a few sample exchanges, which you can skip. Simulation stays off unless you explicitly opt in. If the tool can't pause for questions, it mentions the setting at handoff. Ask the setup agent to change it later and start a fresh conversation afterward.

### 4. Review the profile and try a conversation

Read the private review notes first. Check who said what, where the relationship stands today and which plans changed. If you receive a draft, review the gaps the agent flagged.

In a fresh agent session, open **only the generated `profile/` folder** with read-only access. Ask the agent to start with `AGENTS.md`. Keep the folder intact. Leave the source chats and private working directory out of this session.

- `AGENTS.md` covers the roles, relationship, response patterns and 2–4 representative exchanges.
- `persona/memory/life.md` holds the person's life history. `relationship/memory/shared.md` holds experiences the pair shared.
- `relationship/examples.md` groups exchanges by situation. The agent aims for 30 verified historical exchanges when the evidence supports that many. Your own demonstrations are labeled separately.

### 5. If it sounds off, ask the AI to refine the profile

Try a few messages you held back from the original material. Give the setup agent **your message, the simulated reply and what you think the person would actually say**. Explain where they'd stop and what would prompt them to continue.

> I said “I'm exhausted” and got five suggestions right away. He'd probably just say “what happened?” and let me finish. He'd help me think through options if I asked “what should I do?” Please capture that timing without turning “what happened?” into a catchphrase. I wrote this example myself. Keep it out of our shared history.

Ask the setup agent to update the analysis and demonstrations, rebuild in a new directory and run the strict checks. Keep the old version for comparison. Start a fresh session and try different wording. These changes refine the Markdown profile without training a model. See the [entry requirements](skills/personafold/SKILL.md).

### 6. Use a channel adapter for social platforms

**Connecting to a social platform requires a messaging channel for the running agent.** PersonaFold builds the profile. Use a channel built into your agent or configure a separate adapter to receive and send messages.

```text
Social platform ↔ Messaging channel or adapter ↔ Running agent reading profile/
```

Test the profile inside your agent first. Have the channel route messages and replies by conversation. Avoid adding a second persona or rewriting replies in transit. Keep different contacts in separate sessions and bind this profile only to the authorized conversation. Keep source chats, biographies and review notes off the platform.

Start with a test conversation you control and verify that replies reach only the intended destination. Before involving anyone else, tell them they're talking to an AI simulation and get their consent.

[Local models, file formats and integration](docs/integration.en.md) · [Design and evaluation](docs/design.en.md)

I've shared the reasoning behind this project along with the code. If you've tried something similar, I'd love to hear about it in [Issues](https://github.com/ShanyJin/PersonaFold/issues) or a pull request. Please use fictional examples.

ShanyJin 闪耀金金
