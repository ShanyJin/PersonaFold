# PersonaFold

English · [简体中文](README.zh-CN.md)　|　[User guide](docs/integration.en.md) · [Design notes](docs/design.en.md) · [MIT](LICENSE)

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

## Try it

1. Copy the entire [personafold folder](skills/personafold) into your agent's skills directory. In Codex, look for `~/.codex/skills/personafold/SKILL.md` after installation.
2. Start a new session, attach an authorized two-person chat and tell `$personafold` who to simulate and who they're talking to. A short biography helps, especially if it covers parts of their life that rarely come up in the chat.
3. The agent asks whether to enable life simulation and applies your answer. If it can't pause, it leaves simulation off and mentions the setting afterward. Ask the setup agent to change it at any time.

Read the private review notes first. Open the generated `profile/` folder in your agent tool and point it to `AGENTS.md`. After a mode change, start a new conversation.

Get permission from the people involved. A cloud assistant can see the material you give it. To try fictional data offline, run `python demo.py` from the repository root. No model is required.

[Local models, file formats and integration](docs/integration.en.md) · [Design and evaluation](docs/design.en.md)

I've shared the reasoning behind this project along with the code. If you've tried something similar, I'd love to hear about it in [Issues](https://github.com/ShanyJin/PersonaFold/issues) or a pull request. Please use fictional examples.

ShanyJin 闪耀金金
