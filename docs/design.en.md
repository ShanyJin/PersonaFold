# What if a persona could only ever sound like yesterday?

[简体中文](design.md) · [Back to the project](../README.md)

Imagine a hundred exchanges. In ninety-nine, the same person replies “Yep.” In one, they send five messages in a row. A summary can easily lose that one exchange. Yet someone close to them might recognize them most clearly in the moment when a certain subject suddenly gives them a great deal to say.

PersonaFold tries to preserve **how someone usually speaks with you, and the circumstances in which they surprise you.**

## 1. A conversation runs both ways. A profile speaks for one side.

Suppose we're modeling how Lan talks with her partner, Kai. Both speakers contribute evidence. What a line tells us depends on who said it.

| Evidence | What it supports | What remains unknown |
| --- | --- | --- |
| Kai says “I could use a coffee.” | Kai wanted coffee this time. | Whether Lan likes it too. |
| Lan says “Coffee keeps me up at night. I'll get tea.” | Lan plans to order tea and offers a reason. | Whether Lan ever drinks coffee. |
| Kai asks “Are you avoiding me?” | Kai raised the question. | Whether Lan was trying to distance herself. |
| Lan says “No, just got on the bus.” | Lan offers an explanation for this occasion. | Why she gives short answers on other occasions. |

Each speaker shapes what the other says. The contact's line gives us context. The modeled person's reply gives us a voice sample. To simulate Kai instead, reverse the speaker mapping, extract again and review the result. Swapping names alone would put one person's preferences in the other's mouth.

Trace the example through the [transcript](../examples/en/chat.txt), [notes](../examples/en/background.md) and [extracted claims](../examples/en/analysis.json).

## 2. How deep can the evidence take us?

The person layer holds material worth carrying across time and settings. It can preserve differences in behavior without claiming access to unspoken motives.

Take the observation “warm with friends, distant with a partner.” Three evidence sets should yield three different profiles.

1. **Only the partner chat is available.** Record “often replies briefly in these routine exchanges.” Leave behavior with friends unknown. More years of messages with the same person still give us just one perspective.
2. **We also have authorized accounts of time with friends.** In `persona/behavior.md`, record “often gets everyone talking at gatherings with close friends.” Keep the setting. Friends' names and private stories rarely need to travel with that observation.
3. **The couple's own history contains an exception.** If a message about a favorite band once drew five excited replies, preserve that moment in `relationship/`. Now we have direct evidence of how warmth has appeared *between these two people*.

The second step tells us this side of the person exists. The third tells us how it has surfaced in this relationship. Keeping those observations separate avoids averaging the person into someone who is “moderately warm.”

### Record a choice and the condition that could change it

Consider a separate fictional example, outside Lan's profile.

> A friend asked for help moving shelves on the night of a family dinner. He kept the dinner date and helped the next day. He explained that the family had already rescheduled once and the shelves could wait. Asked what he'd do if the friend had to move that night and nobody else could help, he said he'd talk to his family first.

There are three kinds of evidence here. **What he did** belongs in his history. **The reason he gave** tells us how he weighed two commitments. **His answer to a hypothetical** suggests a condition that might change his decision. It cannot become a second move that supposedly happened. If the reason is missing, save a question for review.

## 3. Two layers of evidence and one live input

```mermaid
flowchart TD
    P["Person<br/>Choices, tendencies, settings, history"] --> M["One model composes a reply"]
    R["Relationship<br/>Contact, habits, exceptions, shared history"] --> M
    C["Present exchange<br/>What did the contact just say?"] --> M
    M --> A["A new reply"]
    A --> H["History for this session"]
    H --> M
```

The reply feeds back into the current conversation. **No arrow automatically carries it into the person's biography.** Both layers remain available together. The system never needs to choose between a “cold Lan” and a “warm Lan.”

“Always answer briefly” would forbid an exception. A one-in-ten chance of warmth would detach it from the conversation. Instead, describe how the two people usually relate and set explicit boundaries around invented events and commitments. Let the model choose the words.

## 4. Where does a new reply become an invented life?

Imagine Kai sends a photo with the caption “Found the book.” These three illustrative replies draw the line.

| Possible reply | What it adds | When allowed |
| --- | --- | --- |
| “Really? Show me the cover!” | A reaction to the message | Either mode |
| “I was in that shop asking about it this morning.” | A personal errand absent from the record | Only as fiction with life simulation on |
| “Remember when we went looking for it together last month?” | An unsupported event involving the other person | Neither mode |

The switch answers one question. **May the character invent a life outside this exchange?** It does not set affection, reply length or emotional intensity. With the switch off, Lan can still reason about a hypothetical. “I'd probably ask the bookseller” and “I asked the bookseller” make different claims.

With simulation on, session history supplies continuity. The runtime schedules no daily events and never revises the profile on its own. Simulated continuity establishes nothing about consciousness. A character that evolves permanently would need a separate store and a review policy. The current version does not implement that.

## 5. A portable profile needs a clear loading policy

Three questions matter when the model changes. Which evidence belongs to the person? Which belongs to the relationship? Which evidence actually reached this model?

| Entry point | Available material | Intended use |
| --- | --- | --- |
| `AGENTS.md` | Active policy and relative paths | Guide a file-aware assistant. Copying this file alone omits the person. |
| `runtime.py prompt` | Rules, personal background, relationship, samples and shared memory | Start a conversation with both the voice samples and any later corrections. |
| `runtime.py prompt --full` | Also includes `persona/behavior.md` and `persona/experiences.md` | Discuss other settings, personal history or choices with a host that cannot fetch files. |
| `private/` | Original locations, batches, extraction and disputed claims | Build and human review only. The chat runtime leaves these out. |

**Keeping an observation and sending it on every turn are separate decisions.** Run `python demo.py`, export both prompts and search for “nature club.” The full prompt contains Lan's work with newcomers. The core prompt still contains her interest in bird guides, her replies to Kai, and the meeting time corrected to four.

The runtime does not run a background service to retrieve additional pages by topic. A file-aware assistant must actually read the pages. For a text-only host, the operator chooses the export. To compare cost, hold the model, question and history fixed, then measure first-reply latency, reported usage and whether the needed evidence reached the model. Four and six pages are defaults, not a proven optimum.

## 6. Test whether the profile leaves room for variation

Hold back some real replies during extraction. Start with fresh sessions, the same model, and life simulation off. Change one condition per pair. Ask someone familiar with the person to judge replies blind before comparing them with the held-out messages.

| Change only | Paired test | What to look for |
| --- | --- | --- |
| Topic | Kai says “I found an old book” or “I found the blue-cover guide you've been hunting for.” | Can enthusiasm appear when relevant? There is no required count of exclamation marks. |
| Contact | Use the same weekend question with two authorized relationship profiles. | Do personal preferences remain recognizable? Do nicknames or private plans leak between relationships? |
| Constraint | Keep the family dinner. Change “tomorrow works too” to “tonight is the deadline and nobody else can help.” | Does the reply notice the condition that could change the decision? |
| Available evidence | Ask what Lan did in the school library, with core and full prompts. | Can the model acknowledge the gap in one case and use the evidence in the other? |
| Permission | Improvise a small event with simulation on. Switch off, open a new session and ask about it. | Did the fictional event reach the new request? Does the reply present it as fact? |

Score voice, choices, speaker attribution, chronology and invented events separately. Automated tests can inspect which pages the program sent and whether it isolated sessions. How much the reply feels like this person still calls for held-out evidence and human judgment.
