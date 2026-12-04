# AI Embroidery Digitizer: notes for Claude

Several Claude sessions, on different Claude subscriptions, work on this project. They do
not share memory. **The `diary/` folder is the shared record.**

## First thing every session: check the diary

1. If other computers push to this repo, `git pull` first.
2. List `diary/`. Read every entry newer than the last one you've read (your marker is the
   memory file `diary-last-read`; with no marker, read the newest 3 entries). You don't need
   to read the whole diary.
3. Update your `diary-last-read` marker to the newest file name.

4. Read `diary/TODO.md`, the shared to-do list.

Full rules and the entry template: `diary/README.md`.

## Every message from Lauren: update the to-do list

Each time she sends something, update `diary/TODO.md`: add what she asked for, move
finished items to Done, list what's waiting on her, and update "Last updated".

## Every time you do something: write a diary entry

At the end of every reply in which you did any work, and right after any push, write a new
file in `diary/`: `YYYY-MM-DD HHMM - short title.md`. Say what was asked, what you did, test
and bench results, what is committed / pushed / left uncommitted, and what's next. Small
turns get short entries. Never edit another session's entry.

## Standing rules from the user (Lauren)

- What it is: see `BRIEF.md`. The goal now is files good enough to sew for customers.
- **Every improvement round starts with a training session**: real YouTube tutorial
  transcripts, classes and articles on that round's weak spot, *before* any code change.
  Skipping it showed in the results. Then general rules, tests, bench run, before/after
  pictures for the user.
- Learn general principles; don't tune to one logo. The Tennessee logo is one test case of
  13 bench designs.
- Never suggest handing work to a professional digitizer. Improve the app itself.
- Plain words in the UI and in messages to the user.
- Measure with `tools/bench.py` (`--no-ai` for fast; the AI critique uses local Ollama
  `qwen3-vl:8b-instruct`). Bench designs and runs live in `%LOCALAPPDATA%\AIDigitizer\bench`.
- The user's real production DST files (in her OneDrive `Documents\USB`) are the quality
  standard; `tools/study.py` keeps only summary numbers. Never copy them into the repo.
- Customer logos and the `sew-out test/` pictures never go into git. Never commit an API key.
- Ink/Stitch is GPL: ideas only, never its code.
- `research_notes/` is gitignored (lives only on Lauren's PC); put anything other sessions
  need in the diary instead.
- Commit as `BookWorm824 <morganscorner93@gmail.com>`. Push only when the user says.
- Run the tests (`pytest`, ~6 min) before saying a change is done.
