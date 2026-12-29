# PersonaFold

English · [简体中文](README.zh-CN.md)　|　[User guide](docs/integration.en.md) · [Design notes](docs/design.en.md) · [MIT](LICENSE)

PersonaFold is an open-source Agent Skill that turns a conversation between two people and optional notes into a Markdown profile. It helps an AI simulate how one of them talks to the other. You can take the profile with you when you change models.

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

## Try it

1. Copy the entire [personafold folder](skills/personafold) into your assistant's skills directory. In Codex, look for `~/.codex/skills/personafold/SKILL.md` after installation. The assistant needs local file access and Python 3.10 or newer.
2. Start a new conversation, attach an authorized two-person chat and tell `$personafold` who to simulate and who they're talking to. A short biography helps, especially if it covers parts of their life that rarely come up in the chat.
3. The assistant asks about life simulation and whether you'd like a prompt to paste into another AI. If it can't pause, it creates just the folder with simulation off and explains the options afterward. You can ask the assistant to change them later.

Read the private review notes first. A file-aware AI starts at `AGENTS.md` inside the profile. Other hosts can use an exported prompt. After a mode change, start a new conversation and replace any prompt you copied elsewhere.

Get permission from the people involved. A cloud assistant can see the material you give it. To try fictional data offline, run `python demo.py` from the repository root. No model is required.

[Local models, file formats and integration](docs/integration.en.md) · [Design and evaluation](docs/design.en.md)

I've shared the reasoning behind this project along with the code. If you've tried something similar, I'd love to hear about it in [Issues](https://github.com/ShanyJin/PersonaFold/issues) or a pull request. Please use fictional examples.

ShanyJin 闪耀金金
