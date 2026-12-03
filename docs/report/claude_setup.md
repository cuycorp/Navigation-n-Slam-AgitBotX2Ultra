# Setting up Claude Code for a new task

A reusable framework, learned on the Botifull homework (SLAM and navigation in ROS 2). Each step says what to create, why, a template to copy, and how it was done here, so the same setup can be rebuilt for any other task.

![From a new task to a delivered result](figures/claude_setup_flow.png)

**Colour code used throughout**

- <span class="tag ess">Essential</span> do it for every task
- <span class="tag rec">Recommended</span> worth it after the first day
- <span class="tag opt">Optional</span> only when it applies

## 1. The idea in one table

Claude Code reads its behaviour from a few places. Each one answers a different question; putting an instruction in the right place is most of the work.

| Priority | Question | Where it goes | Loaded | Example from this project |
|---|---|---|---|---|
| <span class="tag ess">Essential</span> | What is this task, and what matters? | `.claude/CLAUDE.md` | Every session | Goal, key files, laptop limits, chosen stack |
| <span class="tag ess">Essential</span> | What must always (or never) happen? | `.claude/rules/*.md` | Every session, or only for some paths | One slice at a time; log every problem; no Claude co-author |
| <span class="tag rec">Recommended</span> | What procedure do I repeat? | `.claude/skills/<name>/SKILL.md` | When called, e.g. `/slice` | Implement a ticket, then stop for a manual test |
| <span class="tag opt">Optional</span> | What needs a second, independent check? | `.claude/agents/<name>.md` | When asked; runs separately, read-only | `report-reviewer`, `dependency-auditor` |
| <span class="tag rec">Recommended</span> | What should the tool do or not do? | `.claude/settings.json` (shared) or `settings.local.json` (personal) | Always | Commit attribution off; ROS 2 plugin |
| <span class="tag rec">Recommended</span> | What did I learn about how I like to work? | Memory, saved by Claude when you correct it | Every session | "Short answers"; "remind me to take notes" |

**Rule of thumb:** facts go in `CLAUDE.md`, obligations in rules, procedures in skills, reviews in agents, tool behaviour in settings, and personal preferences in memory.

## 2. Setting up a new task, step by step

<span class="tag ess">Essential</span> **Step 0. Write down the task before configuring anything.** Put the brief, the deadline or time budget, the deliverables and how they will be judged in a `docs/` folder. Everything else points to it.
<div class="ex"><b>In this project:</b> the homework PDF, a 10–12 h budget with a hard stop at 15 h, and an evaluator profile (fast working core, rigorous measurement, honest notes).</div>

<span class="tag ess">Essential</span> **Step 1. Create `CLAUDE.md`.** Run `/init` for a first draft, then cut it to what Claude cannot guess. Keep it under a page.

```
# <Task name>
<One paragraph: goal, who will use the result, what "done" means.>

## Key files
- Brief: <path> (budget, deadline)
- Plan: <path>      - Decisions: <path>
- Problem log: <path>   - Notes / report: <path>

## Environment
<OS, hardware limits, how things run (Docker, make, venv), decisions already taken.>

## How we work
The rules in .claude/rules/ always apply. Skills: /<a>, /<b>. Agents: <x>, <y>.
```

<span class="tag ess">Essential</span> **Step 2. Turn your working style into rules.** One file per rule, short, each with *what* and *why*. Use the `paths:` header for rules that only apply to some files.

```
---
paths:            # optional: only for these files
  - "docs/report/**"
---
# <Rule title>
<The rule in one sentence.>
- When: <trigger>
- How: <concrete steps or format>
- Never: <what to avoid>
```

<div class="ex"><b>In this project, six rules:</b> <code>slices</code> (one ticket, manual test, wait for confirmation), <code>tech-stack</code> (smallest install, justify each package), <code>problem-log</code> (log every error, never delete), <code>sources</code> (track sources per question), <code>commits</code> (Conventional Commits, no co-author, commit only when asked), <code>report-writing</code> (top-down answers, report files only).</div>

<span class="tag rec">Recommended</span> **Step 3. Make skills for the procedures you repeat.** A skill is a checklist Claude follows when you type `/name`. Use `disable-model-invocation: true` when only you should start it.

```
---
name: <name>
description: <what it does and when to use it>
argument-hint: "[what to pass]"
disable-model-invocation: true    # only you can start it
---
Do <task> for $ARGUMENTS.
1. Read <inputs>.   2. Check <decisions or limits>.
3. Do the minimum that meets <done criterion>.
4. Record <problems / sources>.
5. Stop and hand over: what changed, how to test it, the done check.
```

<div class="ex"><b>In this project:</b> <code>/slice</code> (one plan ticket, then a manual test), <code>/log-problem</code> (one problem-log entry), <code>/report-section</code> (one report question).</div>

<span class="tag opt">Optional</span> **Step 4. Add read-only reviewer agents.** An agent checks the work with a fresh view. Give it only reading tools so it reports and never edits.

```
---
name: <name>-reviewer
description: Reviews <what> against <criteria>. Use before <moment>.
tools: Read, Grep, Glob
---
Read <files>. Check: 1. <criterion> 2. <criterion> 3. <criterion>.
Don't edit files. End with a table of findings and a one-line verdict.
```

<div class="ex"><b>In this project:</b> <code>report-reviewer</code> (report against the brief) and <code>dependency-auditor</code> (unused or heavy packages).</div>

<span class="tag rec">Recommended</span> **Step 5. Set the tool's behaviour.** In `.claude/settings.local.json` (personal) or `settings.json` (shared with the team): attribution, permissions, plugins.

<div class="ex"><b>In this project:</b> <code>"attribution": {"commit": "", "pr": ""}</code> and the <code>ros2-engineering</code> plugin. In your user settings, pick an output style; the learning style made Claude explain choices and ask you to write key parts.</div>

<span class="tag rec">Recommended</span> **Step 6. Let memory grow, on purpose.** When Claude does something you don't want, or you want it always done a certain way, say so and add "remember this". Check `MEMORY.md` now and then, and delete what is outdated.

<div class="ex"><b>In this project:</b> "short answers", "remind me to take notes and measurements", the README command style, the evaluator profile.</div>

<span class="tag opt">Optional</span> **Step 7. Keep it private, if needed.** Add `.claude/`, `CLAUDE.md` and personal notes to `.gitignore` when the repository is public or shared.

## 3. The working loop

The setup only pays off with a fixed loop. The one used here:

| Phase | What happens | Supported by |
|---|---|---|
| Plan | Split the work into small tickets, each with Goal, Do, Done when, Leave out | Plan file, `CLAUDE.md` |
| Build | One ticket at a time, the minimum that meets "Done when" | `/slice`, rules |
| Test | You run the manual test; Claude waits | `slices` rule |
| Record | Problems, sources, time spent, as they happen | `/log-problem`, `sources` rule, memory |
| Close | Tick the ticket, update the docs, commit (you run it) | `commits` rule |
| Review | Before hand-in, an independent check | Agents |

## 4. Adapting it to other kinds of task

| Task type | Keep | Change |
|---|---|---|
| Coding project | Tickets, manual tests, problem log, commit rules | Rules for your language and tests; a `test-reviewer` agent |
| Research or report | Sources rule, top-down writing, problem log as "open questions" | Skills `/summarize-source`, `/write-section`; a fact-checking agent |
| Data analysis | Problem log, measure-before-claiming | Rules on data versions and reproducibility; skill `/run-experiment` that records parameters and results |
| Learning a new topic | Short answers, memory, learning output style | Skill `/explain` with examples; a glossary file referenced from `CLAUDE.md` |

## 5. Starting checklist

- ☐ <span class="tag ess">Essential</span> Brief, budget and deliverables written in `docs/`.
- ☐ <span class="tag ess">Essential</span> `CLAUDE.md`: goal, key files, environment, how we work (one page).
- ☐ <span class="tag ess">Essential</span> Two to six rules, each with what and why.
- ☐ <span class="tag rec">Recommended</span> One skill per repeated procedure; hand-started ones marked `disable-model-invocation`.
- ☐ <span class="tag opt">Optional</span> At least one read-only reviewer agent for the final deliverable.
- ☐ <span class="tag rec">Recommended</span> Settings: attribution and permissions as you want them; output style chosen.
- ☐ <span class="tag opt">Optional</span> `.gitignore` covers the Claude files if the repository is shared.
- ☐ <span class="tag rec">Recommended</span> After the first day: check memory, and turn repeated corrections into rules.

## 6. Lessons from this project

- **Small tickets with a manual test** kept every step verified; nothing was ticked without your confirmation.
- **Logging problems as they happen** (29 entries) gave the report its "what failed" sections for free.
- **Rules beat repeated reminders:** once written down, behaviours like "no co-author" or "one concern per commit" never had to be repeated.
- **Too much at once slows you down:** keep `CLAUDE.md` short, and move details into rules and skills that load only when needed.
- **Record time as you go:** reconstructing it afterwards needed estimates.
