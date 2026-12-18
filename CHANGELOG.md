# Changelog

All notable changes to this project are documented here. The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and the project uses [Semantic Versioning](https://semver.org/).

## [1.3.1] - 2026-12-18

### Fixed

- `safe-migrations`: the PostgreSQL recipes for foreign keys, check constraints, `NOT NULL`, and unique constraints now say that each phase must be committed separately. Run in one transaction, as most migration tools do by default for a single file, the lock taken to add the constraint is held through the whole validation scan and blocks the table. The skill's principles and red-flag table say the same.

## [1.3.0] - 2026-12-18

A full audit of every skill against the current [Agent Skills specification](https://agentskills.io/specification) and agent documentation. No skill was renamed or removed, and no frontmatter field changed meaning, so existing installs update in place.

### Added

- `fail-loudly`: error-handling judgment. Sorts each failure into bug, expected, transient, or designed fallback, and replaces fallbacks that hide bugs (`catch { return [] }`, placeholder data, defaults for missing settings).
- `performance-profiling`: measure-first optimization. A target, a repeatable measurement, a profile, one change at a time, and before and after numbers.
- `safe-migrations`: schema, data, and contract changes sequenced as expand, migrate, contract, with a rollback plan and approval before anything destructive. Ships `references/database-locks.md` (PostgreSQL, MySQL, SQLite, and a batched backfill pattern).
- `interface-craft`: design judgment for UI that doesn't look generated. Reads the existing design language, commits to one direction, lists the tells of generated interfaces with a replacement for each, covers every state, and requires looking at the rendered result. Ships `references/visual-review.md` (review checklist and starter scales).
- `reviewable-changes`: commits and pull requests a reviewer can verify. One purpose per change, mechanical changes separated from behavioral ones, and commit, push, open a PR, and merge treated as four separate permissions.
- `compatibility` frontmatter on `ci-auditor` and `prior-art-scout`, which need `gh` and network access.
- `test-driven-development`: what to do when an existing test goes red (fix the code, update the expectation openly, or rewrite the test; never skip, delete, or loosen it to get to green).
- `agent-ready-repo`: a table for where each instruction belongs (root guide, nested or path-scoped rule, project skill, hook or CI check), and hooks as enforcement.
- `security-audit`: CI and supply-chain checks (untrusted pull-request code with secrets, expression injection in workflow scripts, unpinned actions, broad tokens) and tool results and MCP output as untrusted input.
- `evidence-before-claims`: evidence rows for UI changes, error paths, and migrations.
- Validator checks: only fields the specification defines, `compatibility` length, body size against the recommended 5,000 tokens, links inside `references/`, links that leave the skill folder, bundled files that no skill mentions, "see `skill`" cross-references to skills that don't exist, and "N skills" counts in the README, manifests, and artwork.
- Unit tests for the validator.

### Changed

- `agent-ready-repo` no longer says Claude Code ignores `AGENTS.md`: it reads it when the project has no `CLAUDE.md`. The template shows the `@AGENTS.md` import for projects that keep both.
- `systematic-debugging` hands "it's slow" to `performance-profiling`; `staff-review`, `plan-before-code`, `evidence-before-claims`, and `senior-engineer` route to the new skills.
- `senior-engineer`: pushing a branch and opening a pull request wait for the user's go-ahead, like other outward-facing actions.
- `parallel-agents`: briefs must answer the questions a subagent can't ask; match the model to the work; don't redo delegated work or invent a result for an agent that hasn't reported.
- `prior-art-scout`: works without `gh`; read the docs for the library version you will install, not the one you remember.
- `plan-before-code`: use the harness's plan mode when there is one, instead of writing planning documents into the repo.
- `deep-modules`: the agent-experience section no longer repeats `agent-ready-repo`.
- `ci-auditor`: names the script by its path relative to the skill, as the specification recommends.

## [1.2.0] - 2026-11-18

### Added

- `npx senior-skills@latest update`: brings installed skills up to the newest release and adds new ones. A copy is replaced without a backup only when a manifest (`.senior-skills.json`) proves it is exactly what was installed. Copies that were edited, or whose origin is unknown, are backed up first. Skills from elsewhere that share a name are left alone unless `--force` is given.
- `npx senior-skills list` (the `--list` flag still works).
- 14 CLI tests (`node --test tests/cli.test.mjs`), run in CI on Node 20 and 24.

### Fixed

- Backups no longer go next to the skills as `<name>.bak-<time>`. Agents could load those folders as duplicate skills, and every forced update across six agents created 90 of them. Backups now live in `~/.senior-skills/backups/<time>/`, for both `npx senior-skills` and `install.sh`.

## [1.1.0] - 2026-11-18

### Added

- `npx senior-skills`: a dependency-free Node.js installer published to npm. It detects the coding agents on the machine and installs every skill for each, with `--agent`, `--dir`, `--only`, `--force`, and `--list`. No clone or fork needed.
- CI checks the npm package contents and runs the installer through `npx`.

### Changed

- README quick start now leads with `npx senior-skills`.

## [1.0.0] - 2026-11-17

### Added

- `senior-engineer`: the flagship operating principles and routing table.
- The Senior Five: `state-machine-hunter`, `prior-art-scout`, `bug-triage`, `finish-the-job`, `ci-auditor`.
- `ci-auditor/scripts/ci_audit.py`: splits GitHub Actions job time into queue, setup, and run; read-only, standard library only, with retries for large runs.
- Core craft skills: `systematic-debugging`, `test-driven-development`, `evidence-before-claims`, `plan-before-code`, `staff-review`, `deep-modules`, `security-audit`, `parallel-agents`, `agent-ready-repo`.
- Manifests for Claude Code (plugin and marketplace), Codex, Cursor, and Gemini CLI.
- `scripts/install.sh` for Claude Code, Codex, Cursor, Gemini CLI, Copilot, OpenCode, Windsurf, or any directory.
- `scripts/validate_skills.py`, unit tests, and a CI workflow.
- Copy-paste prompts in `prompts/the-senior-five.md`.
