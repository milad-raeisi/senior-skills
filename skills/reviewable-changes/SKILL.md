---
name: reviewable-changes
description: Shape work into commits and pull requests a reviewer can verify quickly. Use when about to commit, open or update a pull request, write a commit message or PR description, when a diff has grown past a few hundred lines or mixes refactoring, formatting, and behavior changes, when splitting or stacking a large change, and when the user asks to clean up history or make a PR easier to review. Separates mechanical changes from behavioral ones, sizes each change to one purpose, writes messages that explain why, says how the change was tested and what the reviewer should look at first, and treats commit, push, open a PR, and merge as four separate permissions.
license: MIT
metadata:
  category: craft
  version: "1.3.1"
---

# Reviewable Changes

A reviewer's attention is the scarce resource in shipping code, and it runs out fast. A forty-line change gets read line by line. A fifteen-hundred-line change that renames things, reformats a file, and alters behavior all at once gets a skim and an approval, and the bug in it ships. An agent can produce the second kind in minutes, which makes shaping the change part of the work, not an afterthought.

The goal: someone who wasn't there can confirm the change is correct, in one sitting, without asking you a question.

## Four separate permissions

Committing, pushing, opening a pull request, and merging are four different actions, and being asked for one is not being asked for the next.

| Action | Who sees it | Default |
|---|---|---|
| Commit on a local branch | Nobody else | Fine when the user asked for commits or the project's workflow expects them; otherwise leave the changes uncommitted and say so |
| Push | Everyone with access to the remote; on a public repository, everyone | Ask first, unless the user has told you to push |
| Open a pull request | The same people, plus notifications to reviewers and watchers | Ask first, unless the user has told you to open one |
| Merge | Changes the shared branch and may trigger a deploy or release | Never without an explicit instruction for this change |

"Prepare a pull request" is ambiguous. The safe reading is: get the branch and the description ready locally, show both, and ask whether to push. Publishing can be done a minute later; it can't be undone.

## One purpose per change

A change is the right shape when you can describe it in one sentence without the word "and". If you need "and", you have two changes.

Reviewers check different kinds of change in different ways, so mixing kinds forces them to use the slowest method on everything:

| Kind | How a reviewer verifies it | Keep it |
|---|---|---|
| **Mechanical**: rename, move, reformat, regenerate, lockfile update, codemod | Trusts the tool; spot-checks | In its own commit, with the command that produced it in the message |
| **Refactor**: structure changes, behavior doesn't | Tests unchanged and still passing | Separate from behavior changes |
| **Behavior change**: a feature, a fix | Reads every line, checks the tests | Small, with its tests in the same commit |
| **Unrelated fix** you noticed on the way | Has to work out why it's there | In its own commit or pull request, or as a note in your recap |

Two details that save reviewers the most time:

- **Move, then edit.** Move or rename a file in one commit without changing its content, and edit it in the next. Version control then shows a rename and a small diff, not a deleted file and a new one.
- **Formatting never rides along.** If your editor or formatter touched lines you didn't mean to change, take them out or give them their own commit.

## Size

Aim for a pull request someone can review in one sitting: roughly a few hundred lines of hand-written change. Generated files, lockfiles, and pure moves don't count the same way, but say which parts they are.

When the work is bigger than that, split it. Every piece has to leave the main branch working, with the build and tests passing, so the pieces can be reviewed, merged, reverted, and bisected one at a time.

| Way to split | Use when |
|---|---|
| **Preparatory refactor first**: make the change easy, then make the easy change | The feature needs the code reshaped before it fits |
| **Thin vertical slices**: one narrow path through every layer, then widen | A feature that can start small, perhaps behind a flag |
| **Mechanical change first**: the codemod or rename lands alone | A sweeping rename plus a real change |
| **Stacked pull requests**: each builds on the one before | Steps that depend on each other and are each worth reviewing |
| **Additive first**: new code beside the old, switch over, remove the old later | Migrations and replacements (see `safe-migrations`) |

Splitting by layer (all the database code, then all the API code, then all the UI) is usually the wrong cut: no piece can be tested or used alone.

## Before you commit

Read the staged diff from top to bottom as the reviewer will (`git diff --staged`).

- Debug output, commented-out code, leftover TODOs you added.
- Files that don't belong: secrets and `.env` files, build output, editor and tool folders, large binaries.
- Changes outside the purpose of this commit.
- Tests for the behavior you changed, in the same commit.

Stage by path when the working tree holds anything unrelated. `git add -A` commits whatever happens to be lying there, including another tool's files.

## The commit message

Look at `git log` first and follow the project's convention (prefixes, tense, issue references). Where there is none:

```text
Reject refunds that exceed the captured amount

Partial captures left `amount` at the authorized total, so a refund for
the full authorization passed validation and failed at the processor
with an opaque 402. Validate against `captured_amount` instead.

Fixes #482
```

- **Subject**: what changes, in the imperative, in about 72 characters or fewer, in terms of behavior ("Reject refunds that exceed the captured amount"), not of activity ("Update refund.ts").
- **Body**: why, and anything a reader couldn't work out from the diff: the cause, the constraint, the alternative you rejected. Skip it when the subject says everything.
- Leave out the story of how you got there, and messages like "fix", "wip", "changes", or "address review comments".

## The pull request description

Write it for someone opening the page cold.

```markdown
## What and why
One or two sentences on what is different for users or developers, and the reason.

## How to review
- Start with `billing/refund.ts`: the validation change is the whole behavior change.
- Commit 1 is a pure rename (`git mv`), commit 2 is the fix, commit 3 is tests.
- `package-lock.json` is regenerated; no need to read it.

## Testing
- `npm test`: 214 passed. New test "rejects refund above captured amount" fails without the fix.
- Not tested: the live processor path (needs production keys).

## Risk and rollback
Affects refund validation only. Safe to revert; no data change.
```

Add screenshots for anything visual, and a link to the issue. Keep the description true as the pull request changes: a description of the first version on top of the fifth is worse than none.

## During review

- Add fixes as new commits while a review is in progress, so the reviewer can see what changed since they last looked. Squash at merge if the project does that.
- Reply to each comment with what you did or why not (see `staff-review` for weighing feedback).
- If review uncovers a second, separate problem, it goes in a second change.

## Rewriting history

Tidying your own commits before anyone has seen them is good practice. After that, history is shared.

- Rewrite (amend, squash, reorder) only commits that exist nowhere but your machine.
- A force-push to a branch others may have pulled, or one under review, needs the user's approval. Use `--force-with-lease`, never a bare `--force`.
- Never rewrite the main branch.

## Anti-patterns

| Tempting move | What to do instead |
|---|---|
| One commit: "implement feature" with 40 files | Split by purpose; mechanical parts first |
| Reformatting a file while fixing a line in it | Fix the line; format separately or not at all |
| Renaming and editing a file in one commit | Move first, edit second |
| `git add -A` in a tree with unrelated changes | Stage the paths that belong to this change |
| A description that lists files | Say what changed for the user and where to look hardest |
| "Tests pass" with no detail | Which command, what result, what wasn't run (see `evidence-before-claims`) |
| Pushing and opening the PR because the work is done | Stop, show the branch and the description, and ask |
