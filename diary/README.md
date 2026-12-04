# The diary

A shared work log for every Claude that works on this project, whichever Claude
subscription or computer it runs on. Claude sessions don't share memory, so this folder is
how one session knows what another has done.

## How it works

- **One file per entry**, named `YYYY-MM-DD HHMM - short title.md` (24-hour local time).
  Names sort in time order. One file each means two sessions writing at once never
  overwrite each other and git never has to merge them.
- **Never edit or delete someone else's entry.** If an entry turns out wrong, write a new
  one that says so.
- Entries are plain words, short, and self-contained: a reader may open only the newest few.

## At the start of every session

1. If this is a git checkout that other computers push to, run `git pull` first.
2. List this folder (the file names alone tell you roughly what happened).
3. Find the newest entry you have already read. Your marker is the memory file
   `diary-last-read` if you have one. Otherwise, treat everything as new but open only the
   newest 3 entries, plus older ones whose titles touch what you're about to do.
4. Read every entry newer than your marker, then update the marker to the newest file name.
   You do not need to read the whole diary each time.

## When to write

- **Every time you do something**: at the end of every reply in which you did any work
  (changed a file, ran tests or the bench, researched, committed, pushed), write a new
  entry. A small turn gets a small entry (a few lines are fine).
- Also right away after anything another session must not miss: a push, a change left
  uncommitted, a dead end, a rule the user gave.

## The to-do list: `TODO.md`

- One shared page, edited in place (unlike entries).
- **Every time Lauren sends a message, update it**: add what she asked for, tick and move
  finished items to Done, and list anything waiting on her answer. Update the
  "Last updated" line.

## Entry template

```markdown
# <short title>

- When: YYYY-MM-DD HH:MM to HH:MM
- Who: Claude <model>, <which subscription/computer, if known>
- Asked: <what the user asked, in their words where short>

## Done
- ...

## Results
- Tests: <passed/failed>. Bench run: <stamp, key numbers>.

## Left as is / state now
- Committed? Pushed? Uncommitted files?

## Next
- ...
```
