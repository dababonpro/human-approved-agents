---
name: session-handover
description: "Procedure for ending a working session so the next person or agent can continue without guessing, for moving work out of a long agent thread into a short note that a new session starts from, and for picking up work from an earlier note. Use it when finishing a task, stopping part-way or wrapping up for the day; when handing work to someone else; when a thread-size or idle-thread warning appears; when a thread has passed a few hundred thousand tokens or is about to sit idle for an hour or more; when a new session is told 'handover from session <id>' or 'continue from the last session'; before switching model on long-running work; and when acting on a handover note, session note or earlier claim."
---

# Session handover

The next session knows only what was written down. Leave the facts it needs and nothing else.

A handover also costs less than a long thread. Every message in a session sends the whole thread again. While the prompt cache is warm, that re-read is billed at a fraction of the input price. Once the cache has expired, the next message writes the whole thread to the cache again before it does anything, at 1.25 times the input price for a five-minute cache and 2 times for a one-hour cache. Claude Code keeps the main conversation's cache for one hour on a subscription within plan usage, and for five minutes with an API key, a cloud provider or usage past the plan limit. Auto-compact does not remove either cost: by default it acts when the conversation reaches the model's context limit, or near 400k tokens on models with a 1M window, and a thread is costly to re-read and to rewrite well before that. The sources are under [Evidence](#evidence).

A handover is compaction at a moment the user picks. The work continues in a new session that starts from a note of one or two pages instead of the thread.

## Rules

- **Write it before the break, not after.** While the thread is warm, writing the note costs one ordinary turn. After the cache has expired, the same turn first rewrites the whole thread. If the thread is already cold, use the cold path below.
- **State is checked, not remembered.** Before writing that something is done, committed, pushed or deployed, look: the file exists, the commit is in the log, the branch is where you think it is. A stale line is worse than a missing one, because it is followed.
- **Mark anything unverified as unverified.** The next session will trust what you write.
- **The note is for a reader with no context.** It names files by path, commands in full, people by role, and never says "as discussed" or "the earlier approach".
- **Write facts, not a transcript of files and commands.** The history is already in version control.
- **Use real dates,** not "tomorrow" or "last week", because the note will outlive the session.
- **Keep secrets and personal data out of the note.**
- **Decisions carry their reason, and so do rejections.** The next session will otherwise retry what was already ruled out.
- **One next step.** The note ends with the single first action, exact enough to do without asking.
- **The thread stops after the handover.** Do not keep working in the old session; say where the note is and what to paste into the new one.

## Warm path: this session writes its own note

1. **Check the state on disk:** uncommitted and unpushed work, the current branch, anything running in the background, anything waiting on a person.
2. **Write the note** from the template, to the folder the project's instructions name for handovers, or `handovers/` in the working folder when they name none. File name: `YYYY-MM-DD-<short-topic>.md`. Keep it under about 150 lines.
3. **Save what should outlive this piece of work somewhere durable instead:** a standing preference goes to memory or the project's rules, a commitment to the user's task system. The note holds only what the next session needs.
4. **Tell the user** the path, and the line to paste into a new session: `Continue from <path>`. Then stop.
5. **For work that another person or tool will pick up, or that will wait more than a day,** have a new read-only agent, or a person, start from the note alone and list what it could not answer. Fix the note before you stop.

## Cold path: a new session builds the note for an old one

Use this when the old thread has been idle for longer than its cache lasts. Do not resume it and do not read its transcript file directly.

1. **Get a digest of the old session** (Claude Code only):

   ```text
   python <this skill's folder>/scripts/session_digest.py --session <id or its first 8 characters>
   python <this skill's folder>/scripts/session_digest.py --latest --cwd <the folder that session ran in>
   ```

   The [digest script](scripts/session_digest.py) caps output at 16,000 characters by default. Add `--max-chars 4000` for a shorter digest. It keeps the first request and up to eight recent requests, three replies, 60 file paths and 25 attempted Git or pull request commands. Short commit subjects may appear. Push arguments, tool results, images and subagent threads are omitted. Review the text for private details before sharing it.
2. **Treat the digest as what was said, not what is true.** Check the files and the repository now, as in step 1 of the warm path.
3. **Ask the user only for what neither the digest nor the disk can answer,** in one message.
4. **Write the note** from the template, tell the user where it is, and carry on with the next step in this session.

## Picking up from a note

Before acting on an old note, check each claim it makes against the system of record, such as the repository, the database row or the live ticket, not other notes. Notes go out of date.

## Template

```markdown
# Handover: <topic>

Written <date and time, with time zone>. Check the state below before acting on it.

## Goal
<What the work is for and what done looks like, in two or three sentences.>

## State
- Done and verified: <item, with how it was verified>
- Done, not verified: <item, and what would verify it>
- In progress: <item, and exactly where it stopped>
- Not started: <item>

## Decisions
- <Decision>, because <reason>. Ruled out: <alternative>, because <reason>.

## Rules the user gave in this thread
- <Only those not already saved in the project's rules or memory.>

## Where things are
- <path or URL>: <what it is>

## How to run and check
<Commands in the shell the reader will use, with the expected result.>

## Waiting on
- <Person or event>: <what, since when>

## Next step
<The single first action.>
```

## Common failures

| Failure | Why it happens | Fix |
|---|---|---|
| The note is a story of the session | It is written from memory, in order | Fill the template; state and next step first, history only as decisions |
| "Done" items are not done | The thread said so hours ago | Check each one on disk before writing it |
| The handover is written after the break | The warning came on return | Use the cold path from a new session; make the handover the last act of a working block next time |
| The old thread is resumed "just to ask it for the note" | It feels quicker | That pays the full rewrite; use the digest script |
| Work carries on in the old thread afterwards | One more small thing | Stop; do it in the new session |
| A standing rule lives only in the note | It was said in passing | Save it where rules are kept, and leave it out of the note |

## Thread cost warning (optional, Claude Code)

`scripts/thread_nudge.py` is a Claude Code hook that tells the user when a handover is worth asking for. It needs Python 3.10 or later and nothing else.

- **When a reply ends** (`Stop`): the first time the thread passes 200k tokens, and at each further 200k, it shows one line with the thread's size and what a rewrite would cost. It does not make the model continue.
- **When a message is sent** (`UserPromptSubmit`): if the thread holds 150k tokens or more and has been idle for an hour or more, it holds the message once and says what continuing will cost. Sending the message again goes through. Slash commands always go through.

It reads token counts, the model name and the time of the last reply from the session's transcript, and keeps one small file per session under `~/.claude/thread-nudge/`. Any error lets the message through.

**Install.** Read both scripts first, the way you would read code from a stranger. Copy this skill's folder to where your agent loads skills, then add both entries to `~/.claude/settings.json`, merging with any `hooks` you already have:

```json
{
  "hooks": {
    "Stop": [
      { "hooks": [{ "type": "command", "command": "python ~/.claude/skills/session-handover/scripts/thread_nudge.py", "timeout": 10 }] }
    ],
    "UserPromptSubmit": [
      { "hooks": [{ "type": "command", "command": "python ~/.claude/skills/session-handover/scripts/thread_nudge.py", "timeout": 10 }] }
    ]
  }
}
```

Change the path if the folder is somewhere else, and write it in full if your shell does not expand `~`. Use `python3` where `python` is not a command: if the command is missing, the hook does nothing and gives no sign.

**Set it for how you pay.** The top of `thread_nudge.py` has the settings:

- `CACHE_MINUTES` and `CACHE_WRITE_MULTIPLIER` are 60 and 2.0, for the one-hour cache. With an API key, a cloud provider or usage past the plan limit, set them to 5 and 1.25. The hold then applies after any pause of five minutes or more on a large thread.
- `INPUT_PRICE` holds list prices as read on 15 December 2026. Prices change, so check the pricing page and edit the table. A model that is not in the table gets a warning with no dollar figure.
- On a subscription, the dollar figure is what the same tokens would cost at API list price. It is not what you are billed.

## Evidence

- **Vendor documentation,** read 15 December 2026. Cache lifetimes and write prices: [prompt caching](https://platform.claude.com/docs/en/build-with-claude/prompt-caching) and [pricing](https://platform.claude.com/docs/en/about-claude/pricing). Which lifetime Claude Code uses: [Claude Code prompt caching](https://code.claude.com/docs/en/prompt-caching). When auto-compact acts: [model configuration](https://code.claude.com/docs/en/model-config). Hook input, output and settings: [hooks](https://code.claude.com/docs/en/hooks). Where transcripts are kept: [the `.claude` directory](https://code.claude.com/docs/en/claude-directory). The hooks page does not say that a `Stop` hook's `systemMessage` is shown, only that the field is a warning shown to the user in general.
- **One person's measurement.** The figures come from one month of one person's sessions at API list prices: about a quarter of one workspace's spend was rewrites after more than an hour idle, and about a seventh was re-reading context beyond 200k tokens. That is one person and one month. Your share may be very different.
- **What has been seen working.** The maintainer saw the `Stop` warning line in the Claude desktop app, with an earlier private version of this hook. The idle hold has only been simulated, not seen live. The published script differs in its settings, state folder and wording. It has been run by hand, with made-up input on standard input, and not yet as a live hook. The scripts read the transcript's format as it was on 15 December 2026, which is not a documented interface and may change.
- **Not yet tried widely.** This skill has not yet been through many real handovers, and nobody has measured what it saves.

---

*Part of the Human-Approved Agent Playbook by DababonPro IT Solutions. Copyright (c) 2026 DababonPro IT Solutions. Licensed under the MIT licence; the full text is in the `LICENSE` file in this folder.*
