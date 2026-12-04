# Instructions for coding agents

This file is for coding agents that work in this repository. Some tools read it as it is, and
others read it through `CLAUDE.md`, which brings this file in. People should start with
`README.md`.

## What this repository is

tld-basecamp: Python tools for The Long Dark survival saves. They list what a save holds,
check that a save rebuilds byte for byte, change single values, and put an edited file in
place after a checked backup.

| Layer | Where | Status |
|---|---|---|
| Python tools | `The Long Dark Save Editor 2/SaveExtractor` | The product. All work happens here |
| C# editor | The rest of `The Long Dark Save Editor 2` | Reference only. Do not change it |

`SaveExtractor/README.md` is the user guide and lists every tool. Read the part about a tool
before you change that tool, and update it in the same change.

## What to work on

The owner decides what is built and in what order. The plan, and the state of each piece, is
in `The Long Dark Save Editor 2/SaveExtractor/ROADMAP.md`. Do not start an item from it on
your own: ask the owner which one to take. When a change finishes or advances an item,
update that file in the same commit.

## Commands

Run these from `The Long Dark Save Editor 2/SaveExtractor`.

```
python -m unittest                       # the whole suite, a few seconds
python -m unittest test_tld_save_edit    # one test file
```

To include the checks against real saves (they only read the saves, and take ten to fifteen
minutes), point `TLD_SAVE_DIR` at a save folder first. In PowerShell:

```
$env:TLD_SAVE_DIR = "$env:LOCALAPPDATA\Hinterland\TheLongDark\Survival"
python -m unittest
```

Style checks, when the two tools are installed:

```
python -m pycodestyle --max-line-length=112 FILE
python -m pyflakes FILE
```

GitHub runs the suite on every push to `master` and to a branch whose name begins with
`check/`, and on every pull request, on Windows and Linux with Python 3.9 through 3.14. The
workflow is `.github/workflows/tests.yml`.

## Rules for saves

1. Never write to a live save folder. One tool changes a live save, `tld_save_apply.py`,
   and only a person runs its `apply` and `restore` commands. An agent does not.
2. Never commit a save, a backup, a report, or any other file from someone's game folder or
   home folder. One file is the exception, by the owner's decision:
   `SaveExtractor/tld_item_records.jsonl`, the item records that ship with the tool.
   `build-records` made it from the inventories of real saves, without the values that
   belong to a save. An agent does not rebuild or replace it without the owner's word.
3. Tests build their own small saves. Checks against real saves only read them and write to
   temporary folders.
4. An edit must prove its own result, the way `tld_save_edit.py` does: the edited save
   rebuilds exactly, and it differs from the original in exactly the value that was asked for.
5. A new kind of edit counts as "not tested in game" until the owner has loaded an edited
   save in the game. Until then the README and the command's own output say so.
6. Nothing of a real save goes into a file, a commit message or pull request text: no output
   of a tool, no number of saves or of items, no value copied from a save, no name that a
   player typed, and no date of a test. Say what was checked on real saves and how it came
   out, in words. The outputs in `README.md` come from the two invented saves that
   `tld_example_save.py` writes, and `test_readme_examples.py` compares them with what the
   tools print. Tests use invented values. What the game showed on its screen for a weight or
   a volume is a measurement of the game and may be written down.

## The save format in brief

A save file is LZF-compressed JSON. Its `m_Dict` maps entry names (`boot`, `global`, and one
per scene) to base64 text, and each of those holds another LZF-compressed JSON document.
Inside them, some text values hold one more JSON document. `tld_save_codec.py` decodes every
layer and encodes it back to the same bytes. Use it. Do not write new decoding code.

- Numbers stay exactly as the game wrote them (`Number` in `tld_save_codec.py`). A number
  that goes through `float` can come back in another form, and then the save no longer
  rebuilds byte for byte.
- Field names such as `m_SearializedGear` are the game's own spelling. Do not correct them.
- `tld_taxonomy.py` is the one item table. For a prefab name, trust the game's catalogs
  first, then real saves, then `Helpers/ItemDictionary.cs`, and the wiki last. For the name
  the game shows, trust the game's own text first: `GAME_NAMES` in that file.
  `tld_game_names.py check` compares that table with an installed game.

## Rules for code

- Python 3.9 or newer, standard library only. Two tools need a package: `tld_wiki_updater.py`
  and its tests use `requests`, and `tld_game_names.py` uses `UnityPy` to read the game's own
  files. Nothing that reads or changes a save needs either one.
- Type hints on everything new. `pathlib` for paths and `argparse` for command lines.
- Handle errors explicitly, with a message that a player can act on.
- No TODOs, stubs or placeholders.
- Lines up to 112 characters. Add no new `pycodestyle` or `pyflakes` findings. Older files
  have a few. Leave those alone unless the task is to fix them.
- One concern per change. No refactoring that the task does not need.
- Plain American English in messages, comments and documents.

## How a change is proven

Decide how the change will be proven before you write it. Put the evidence in the commit
message:

- New tests that fail without the change.
- The whole suite passing on your machine. GitHub runs it again before the commit reaches
  `master`.
- When real saves are at hand: the suite with `TLD_SAVE_DIR` set. For a change to a reader,
  also a before and after comparison of everything it produces.
- What is still unproven, said plainly.

## Workflow

- A change is one commit on top of `master`. An agent opens no pull request: a pull request
  can carry the name of the tool that opened it, and nothing in this repository names a tool.
- The commit goes first to a branch named `check/` and a short name. GitHub runs the suite on
  that branch. When every run has passed, the same commit goes to `master` by a fast-forward
  push. An agent pushes to `master` only when the owner has said that it may.
- After each push to `master`, the workflow `.github/workflows/sweep.yml` deletes every
  `check/` branch whose commit `master` holds. An agent deletes no branch.
- A commit that fails on GitHub does not go to `master`. A corrected commit takes its place,
  on a `check/` branch of another name. The branch of the failed commit stays until the owner
  deletes it.
- No force pushes, and no rewritten history on `master`.
- A commit message has a title and four parts: What, Why, Evidence, Limits.
- Never open a pull request, an issue or a comment on the repository this one was forked
  from, or on anyone else's.
- Git operations belong to one agent: the one the owner has given access to GitHub. It
  commits and pushes, and is the only agent that asks the owner to run a git command. Any
  other agent may recommend a git operation in its report. It does not run one that changes
  the repository, and it does not ask the owner to run one. It keeps its own files in a work
  folder that git does not track, which the owner names.
- Every commit carries the owner's git identity and no other. Commit messages, pull request
  text and files name no tool and no agent, and hold no co-author lines and no links to a
  tool's sessions.

## Stop and ask the owner first

- A new dependency.
- A change outside `SaveExtractor`, apart from this file, `CLAUDE.md` and
  `.github/workflows/tests.yml`.
- Any change to the C# code.
- Deleting files, changing repository settings, or publishing a release.
- A check that fails on a real save.
- Anything that would run against a live save.

## Privacy

This repository is public. Keep user names, email addresses, machine names, tokens and
personal paths out of files, commit messages and pull request text. In examples, write
`C:\Users\you` or `%USERPROFILE%`.
