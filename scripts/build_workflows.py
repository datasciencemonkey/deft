"""Build the four DEFT workflow files from one shared text.

PartyFact (Base), PartyFact Parallel, PartyFact Critic and PartyFact Critic
Parallel share most of their step text. Edit it here, not in the JSON:

    python3 scripts/build_workflows.py

The script keeps each file's `_export` block and prints sizes. Omnigent limits:
description <= 2000 characters, plan <= 32,768 bytes. To update a saved
workflow in place, PATCH /v1/workflows/<id> with {description, steps}.
"""
import json, os, sys
W = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'workflows') + os.sep
PB = "\n\n**Parallel mode (inner loop only; N > 1; skip when N = 1):**\n"

S = {}  # id -> (name, goal)
S['preflight_and_init'] = ("Check prerequisites and set up the factory", r"""**Inputs:** the target repo (owner/repo or local path), optional factory name, optional tracker override, and the Databricks CLI profile (the human chooses it).

**What it does:**
- Checks prerequisites: Superpowers skills, Databricks CLI and Genie, profile auth, and GitHub CLI auth (plus Jira MCP if Jira is already chosen).
- Resolves or clones the repo, sets repo-specific SSH push auth if needed, git-excludes factory folders, and prunes finished worktrees.
- Creates `.factory/<name>/`.

**Outputs:** verified prerequisites and a git-ignored `.factory/<name>/` (`FACTORY.md`, `state.json`, `specs/`, `plans/`).

**Details:**
- **Roles:** the Director is this main factory session; the human is the person running it.
- **Mandatory gates** (don't continue until all pass):
  - Superpowers skills: `brainstorming`, `writing-plans`, `using-git-worktrees`, `subagent-driven-development`, `test-driven-development`, `verification-before-completion`, `finishing-a-development-branch`.
  - `databricks --version` (≥ 1.31.0), `databricks genie ask --help` and `databricks current-user me --profile <profile>`. Never substitute a profile the human didn't approve.
  - `gh auth status`, always. If Jira is already chosen (run input, a `^[A-Z][A-Z0-9_]+-\d+$` key, a `jql:` prefix, or `FACTORY.md`), check `jira_get_service_info` now; otherwise the tracker is chosen in step 2 and checked in step 3.
- Add `.factory/`, `.human_docs/` and `.omc/` to `<repo>/.git/info/exclude`.
- Cleanup: remove local worktrees and branches whose PR is `MERGED` or `CLOSED` and whose tree is clean (`git status --porcelain` empty). Never delete remote branches or anything tied to an open PR.
- Record in `FACTORY.md`: a generic, cross-project change to the factory workflows needs an independent `Agent(model="opus")` review and is adopted only if Opus is very confident.""")

S['director_interview_and_spec_gate'] = ("Interview, design spec and Opus READY gate", r"""**Inputs:** `.factory/<name>/`, the repo, available Databricks and enterprise MCP servers, and Genie One on the profile.

**What it does:**
- On the first run, interviews the human with Superpowers brainstorming, grounded in Genie One and the MCPs, to capture the work-item source, project context, tenets, required skills and MCPs, knowledge sources, and the two verification policies below.
- Writes the design spec and clears an independent Opus READY gate.
- Saves `FACTORY.md`, sets `factory_status: "on"` in `state.json`, and opens the dashboard.

**Outputs:** a design spec that is `READY` with zero blocking findings, `FACTORY.md`, `state.json`, and a live `dashboard.html` (animated, phone-friendly).

**Details:**
- Later runs skip the interview when `FACTORY.md` exists, unless run inputs override the tracker or project config.
- **Work-item source** (first run, if not set by run input): GitHub Issues (`github`); Jira (`jira`: project key or default JQL, optional `jira.priority_map`, `jira.comment` preference, opt-in `jira.create`); or direct prompt with no tracker (`prompt`). Save it in `FACTORY.md`; steps 3–9 use it without asking again.
- **Opus gate:** a fresh, un-anchored `Agent(model="opus")` (never given earlier rounds' findings or verdicts) reviews the spec and work breakdown and returns `RETHINK`, `REVISE` or `READY`. A finding is `BLOCKING` only if an independent builder would have to guess, could reasonably build the wrong thing, or could not objectively verify completion (each blocker must cite the spec/item location and the exact unanswered question). Everything else is `NON-BLOCKING`.
  - `READY` (zero blocking): go to step 3. Fix cheap non-blocking notes now or carry them into items; never block on them.
  - `REVISE`: fix every blocking finding, confirm the earlier ones are addressed, and run a fresh gate. After 3 `REVISE` rounds, escalate the open blockers and the design tension to the human.
  - `RETHINK`: a fundamental flaw in architecture, scope or assumptions. Go back to the human now; this doesn't use a `REVISE` round.
- **Verification policies in `FACTORY.md`:** (1) real-runtime testing: no behavioral stand-ins (such as SQLite for Postgres) when an embedded real runtime exists; (2) how to exercise the real artifact: CLI, live HTTP endpoint, sample pipeline run, or real-browser Playwright CUJ with screenshot inspection for web UIs, plus any target viewports or accessibility rules.
- Open `dashboard.html` with `ui_open_file` at each stage change.""")

S['harness_and_pull_issues'] = ("Set up the repo harness and queue work items", r"""**Inputs:** the `READY` spec, `FACTORY.md` (with the work-item source), open factory PRs, and the local build and test toolchain.

**What it does:**
- Writes or updates `AGENTS.md` (with thin `CLAUDE.md` and `GEMINI.md` pointers when useful), `.gitignore`, and a static `project-knowhow/README.md`.
- On resume, first addresses unresolved human review comments on open factory PRs.
- Pulls eligible work items from the tracker and writes the ordered queue to `state.json`.

**Outputs:** the harness files, addressed PR feedback, and an ordered queue on `dashboard.html`.

**Details:**
- Never commit to the default branch; harness files go in the first PR, on a feature branch.
- `project-knowhow/README.md` is written once and only states the convention ("list `project-knowhow/*.md` and read topic files whose filename or `description:` matches your task"). It never holds a per-file index.
- **PR feedback:** list open factory PRs with `gh pr list --state open --json number,headRefName,url`. Fix each unresolved human comment in the PR's worktree with TDD and fresh verification (3-attempt cap), push, and reply to each thread. Never resolve a thread for the reviewer; escalate unclear comments to the human.
- **Eligible items:** open, and not blocked, wontfix, duplicate, needs-info, covered by an open PR, or claimed by a sibling factory.
- **Tracker adapter** (used by steps 3–9):
  - `tracker`: `github`, `jira` or `prompt`, one per run. Precedence: run input > `FACTORY.md` > auto-detect (`^[A-Z][A-Z0-9_]+-\d+$` or `jql:` → `jira`; `123` or `#123` → `github`). For Jira, confirm `jira_get_service_info` and save the Jira base URL in `FACTORY.md`.
  - `item-id`: `issue-<N>` (GitHub), the lowercase key such as `pe-1234` (Jira), or `task-<N>` (prompt). Store `{tracker, key, issue_id, pr, comment_id}` in `state.json`, so moved or renamed Jira keys keep their branch.
  - `tracker.list` / `tracker.get`:
    - GitHub: `gh issue list --repo <owner/repo> --state open --json number,title,body,labels,assignees,milestone,createdAt,comments --limit 50`.
    - Jira: `jira_read_api_call("issues.search", {"jql": "<filter> AND statusCategory != Done AND issuetype != Epic", "max_results": 50})`, then `jira_batch_read_api_call` with `issues.get` for full descriptions, comments and links (flatten ADF to plain text; note unreadable images and attachments). Filter on `statusCategory`, never status names. Sub-tasks belong to their parent. Map priority only through `jira.priority_map`; never guess.
    - Prompt: split the `READY` spec into ordered `task-<N>` items in `state.json`, with no tracker calls.
  - **Deferral:** an item that depends on an unmerged PR, on an inward `Blocks` link ("is blocked by", or the configured link type) whose `statusCategory != Done`, or on an unreadable cross-project blocker is marked `waiting-on <ref>`; take the next independent item. If none remain, stop and report.
  - `tracker.ref`: GitHub → `Closes #<N>` in the PR body. Jira → title prefix `[<KEY>]` and body `[<KEY>] <jira_url>/browse/<KEY>`; never put smart-commit verbs (`#close`, `#resolve`, `#done`) after a key. Prompt → none.
  - `tracker.comment`: Jira only; skip it if `jira.comment: false`. Post one minimal ADF comment linking the PR, skipping it if a `factory-pr:<repo>#<N>` comment already exists. Never post public or partner-visible comments on Jira Service Management portals (mark internal, or skip). Never transition or close tickets. A write `403` becomes a PR note, not a failed run.
  - `tracker.create`: GitHub → `gh issue create` (deduped). Jira → only if `FACTORY.md` defines `jira.create` (project, issue type, and fixed values for every mandatory custom field, validated once with `issues.get_create_metadata`; dedupe by label and source key via JQL; no assignee); otherwise write to `.factory/<name>/backlog.md` (or the milestone report) and note it in the PR. Prompt → append to `backlog.md` (or the milestone report).
- **Confidentiality:** when the tracker is Jira and `gh repo view --json visibility` is not `PRIVATE` or `INTERNAL`, never copy Jira descriptions or comments into PR bodies or committed files. Reference only the key and a minimal paraphrase of the scope.""")

S['plan_and_design'] = ("Write the item spec and TDD plan", r"""**Inputs:** the next queued item (`tracker.get`), `AGENTS.md`, `project-knowhow/*.md`, `FACTORY.md`, and the repo's source and tests.

**What it does:**
- Checks the `factory_status` switch in `state.json`, reads the matching `project-knowhow/` files, and moves the dashboard to Spec, then Plan.
- Writes the item spec and runs a fresh builder-readiness check, resolving open questions itself first (order below).
- Writes a bite-sized TDD plan.

**Outputs:** `.factory/<name>/specs/<item-id>.md`, `.factory/<name>/plans/<item-id>.md`, logged rulings, and a refreshed dashboard.

**Details:**
- Use `superpowers:writing-plans`. Plans stay out of PR diffs.
- **Compatibility:** if the item changes persisted data or schemas, public API or CLI contracts, or deployed state, the spec covers compatibility and migration impact, and the plan states the impact and includes a test against realistic existing data or old-format input.
- Apply step 3's confidentiality rule to Jira-sourced specs on public repos, and note any unreadable Jira attachments or images.
- **Resolution order:** `FACTORY.md`, `project-knowhow/` and the repo → MCPs, Genie One and web search → a reversible, logged ruling → escalate that one item. Never stall unrelated items.""")

S['execute_tdd_and_cuj'] = ("Build with TDD in an isolated worktree and verify the real artifact", r"""**Inputs:** the item's spec and plan, `AGENTS.md`, `project-knowhow/*.md`, and the latest `origin/<base>`.

**What it does:**
- Creates a worktree on `factory/<name>/<item-id>-<slug>` from a fresh `origin/<base>`, and records baseline test failures before editing.
- Builds each plan task with strict Red-Green-Refactor TDD: one atomic local commit per green task.
- Exercises every changed behavior in the real running artifact.

**Outputs:** a worktree with green atomic commits, passing unit, integration and real-artifact checks (with inspected screenshots for UI work), every started process stopped, and an updated dashboard.

**Details:**
- Use `superpowers:using-git-worktrees`, `superpowers:subagent-driven-development` and `superpowers:test-driven-development`.
- **Base and baseline:** `git fetch origin`, then branch from `origin/<base>`; never commit on the default branch. Run the tests before editing and record the exact pre-existing failures in `state.json`, so later gates can tell them from regressions.
- **Commits:** make one atomic local commit per task once it is green (tests pass, refactor done). Never commit red. On resume, skip tasks already in `git log`.
- **Retry cap (whole factory):** any failing gate (TDD task, CUJ, review, CI or PR-comment fix) gets at most 3 fix attempts. Then mark the item `blocked` with diagnostics in `state.json` and the dashboard, keep its worktree, and move to the next independent item. File scope creep with `tracker.create` (step 3) instead of growing the PR.
- **Real artifact** (as `FACTORY.md` describes): use real embedded runtimes over shims, run on free or ephemeral ports, confirm the responding process belongs to this worktree, and kill every process you started. Web UIs: headless Playwright with `/usr/bin/google-chrome`, screenshots in git-ignored `.factory/<name>/cuj-screenshots/`, inspect them, fail on any uncaught console error or unexpected failed request, and run design checks such as `impeccable detect --json --changed` when available.
- Check `factory_status` in `state.json` between tasks. If it is OFF, finish the current commit cleanly and stop.""")

S['capture_learnings'] = ("Capture verified learnings in project-knowhow/", r"""**Inputs:** the worktree diff, what tests, CUJs and review turned up, and the existing `project-knowhow/*.md` files.

**What it does:**
- Saves only verified, non-obvious engineering learnings (runtime quirks, security pitfalls, test and Playwright traps, lockfile and CI rules), one topic per file.
- Commits them on the feature branch.

**Outputs:** one or more learning files committed on the branch, or a note that there was nothing non-obvious.

**Details:**
- Write each learning to `project-knowhow/<topic>.md`, starting with frontmatter `description: <one-line summary>`.
- Never edit `project-knowhow/README.md` in a PR; that avoids conflicts between open PRs.
- Machine, workspace and CLI-profile quirks go in git-ignored `FACTORY.md`, not `project-knowhow/`. Update `AGENTS.md` only for a rare repo-wide invariant.
- Facts only: no filler, raw logs, partner or customer confidential details, or secrets.
- Read `project-knowhow/*.md` before every later item.""")

S['verify_and_open_pr'] = ("Final review, fresh verification and open the PR", r"""**Inputs:** the finished worktree (learnings committed), the item text, `FACTORY.md`, the `state.json` baseline, and the full verification commands.

**What it does:**
- Syncs with `origin/<base>`, then runs an un-anchored final review, fresh full verification, and a scan of the whole branch diff.
- Pushes the branch, opens a PR with `tracker.ref`, and links back with `tracker.comment` where it applies.
- Watches CI, updates `FACTORY.md`, `state.json` and the dashboard, then replans for the next queued item (or goes `IDLE — WATCHING` when the queue is empty and watch mode is on).

**Outputs:** the PR URL (linked to its issue or ticket), a clean diff scan, fresh verification evidence, and green CI (or `blocked` diagnostics), plus an updated dashboard.

**Details:**
- Use `superpowers:verification-before-completion` and `superpowers:finishing-a-development-branch`, pre-authorized for push and PR creation only. Never merge without the human's explicit approval (`gh pr merge`), never push to the default branch, and never close Jira tickets.
- **Sync first:** fetch, then merge or rebase `origin/<base>`, before the review and verification.
- **Final review:** a fresh subagent gets only the item text and `git diff origin/<base>...HEAD`, never the plan's reasoning. Rubric: (1) correctness and edge cases, (2) security, (3) backward compatibility, (4) docs and `.env.example` updated when user-visible behavior, flags or env vars change, (5) justified new dependencies, (6) diff cleanliness. Fix only blocking findings (3-attempt cap).
- **Pre-push scan** of `git diff origin/<base>...HEAD`, including public lockfiles such as `uv.lock` and `package-lock.json`: secrets, tokens, keys, internal hostnames or proxy URLs, partner or customer confidential details (on public repos), PII, and stray binaries. If anything turns up, fix it and don't push.
- **Linkback:** put `tracker.ref` in the PR title or body, and run `tracker.comment` as step 3 defines it (never fail the run on a Jira `403`).
- **CI:** if checks exist, watch them. Classify each failure as PR-caused, flake or pre-existing (against step 5's baseline); fix or rerun (3-attempt cap), else mark `blocked` with diagnostics. If the repo has no PR CI, say so in the PR summary.
- Apply the human's in-session change requests in the PR's worktree before moving on.""")

S['expert_review_panel'] = ("Expert review panel after a milestone (optional)", r"""**Inputs:** the merged milestone on the default branch, the tenets and domains in `FACTORY.md`, optional cap overrides, and optional `skills/expert-review-panel/SKILL.md`.

**What it does:**
- When a milestone completes, or the run asks for it, runs parallel domain-expert reviewers suited to the project (for example Security, Design/UI, Backend/API, AI/ML) that inspect the live codebase and reproduce concrete defects.
- Files only `P0`/`P1` findings, labelled `ai-expert-review:<domain>`, capped per expert; the rest go to a local report.
- Puts the highest-leverage filed items in the next cycle's queue. On routine runs with no milestone review requested, skips with a note.

**Outputs:** capped `P0`/`P1` items, `.factory/<name>/reviews/milestone-<M>.md`, or `skipped (not a milestone)`.

**Details:**
- Spawn fresh, un-anchored `Agent(model="fable")` reviewers in parallel, one per relevant domain, grounded in repo files and real runtime checks. No generic nitpicks.
- **Default cap:** file `P0`/`P1` via `tracker.create` (step 3), at most 3 per expert, deduped against open items. `P2`/`P3`, overflow, prompt mode, and Jira without `jira.create` go to the milestone report. Run inputs or `FACTORY.md` can override the severity and the cap.
- The `<domain>` slug has no spaces. Create GitHub labels idempotently (`gh label create ... --force`).
- If the repo has `skills/expert-review-panel/SKILL.md`, follow its rubric and tenets.
- If the human asks to process the top items now, replan with `sys_journal_write_plan` to run another TDD-to-PR cycle before `report_results`.""")

S['report_results'] = ("Report results", r"""**Inputs:** `FACTORY.md`, `state.json`, PR URLs, linked issues or tickets, CI statuses, `project-knowhow/` entries, expert-review items and reports, and blocked or waiting items.

**What it does:**
- Prunes clean local worktrees and branches whose PRs are merged or closed, keeping every open-PR worktree.
- Writes a short final report.
- Finalizes the dashboard and makes sure `.factory/<name>/` is saved for an instant resume.

**Outputs:** the final report, pruned worktrees, and the final dashboard.

**Details:**
- The report covers: each PR opened or merged and its work item (issue, ticket or prompt task); review feedback addressed; CI and real-artifact (CUJ) evidence; learnings; rulings; expert-panel items and reports; active worktrees; and blocked, waiting and remaining items.
- Cleanup rule as in step 1. Never delete remote branches, or worktrees of PRs still awaiting feedback or merge.
- Cancel any active workflow progress timer once every step is done.""")

PAR = {
'preflight_and_init': r"""

**Parallel input (every run):** take `parallel` from the run input, else `FACTORY.md`, else `1` (`auto` means the cap). Effective N = min(`parallel`, max(1, floor(vCPUs / 2))), using `nproc` on Linux. Use N = 1 while `AGENTS.md`, `.gitignore` and `project-knowhow/README.md` are not yet on `origin/<base>`, or when the Director's working directory is not the repo's main checkout (native worktree isolation branches from it). Record N in `state.json`. With N = 1, every step runs exactly as written above its Parallel block."""
 + PB + r"""- Also confirm `superpowers:dispatching-parallel-agents`.
- Also add `.claude/worktrees/` and `.superpowers/` to `.git/info/exclude` (native worktrees and SDD ledgers live there).""",
'plan_and_design': PB + r"""- Plan every eligible queued item up front (spec and plan for each). Each plan ends with one `FILES:` line listing every file it will create or modify, including implied ones (package exports, shared config, fixtures).
- Pick the batch with `superpowers:dispatching-parallel-agents`, in queue order. An item is ready when it is unblocked, its `FILES` overlap no earlier ready item and no open factory PR branch (`git diff --name-only origin/<base>...origin/<branch>` for each `factory/<name>/` head in `gh pr list --state open`), and its verification shares nothing outside its worktree with an earlier ready item (deploy target, app, workspace path, schema, fixed port or database) unless `FACTORY.md` gives a per-item name for it.
- Defer the rest, noting the overlapping file and item or branch; reconsider them in the next batch. When in doubt, defer: serial is always correct.""",
'execute_tdd_and_cuj': PB + r"""- **Dispatch:** the Director runs `git fetch origin` once, then sends up to N workers in one message, one per ready item, each an `Agent` with `isolation: "worktree"`. Each worker is the `superpowers:subagent-driven-development` controller for its own plan and runs steps 5–7 for its item, as written, except where the worker rules differ. SDD stays sequential inside a worker; only separate items run in parallel.
- **Worker brief:** steps 5–7 verbatim; the item id, tracker ref, spec and plan paths, branch and base; step 3's confidentiality rule when it applies; and these worker rules, which override the step text:
  - You are already isolated: follow `superpowers:using-git-worktrees` Step 0 and don't create another worktree.
  - Run `git switch --no-track -c factory/<name>/<item-id>-<slug> origin/<base>`. Don't run `git fetch`; sync against the `origin/<base>` the Director fetched.
  - Touch only your plan's `FILES`, your learnings file and `<main checkout>/.factory/<name>/cuj-screenshots/<item-id>/`. If you need any other file, return `blocked: needs <file>`.
  - Step 7's un-anchored final review is mandatory; no `Ruling:` skips it.
  - Ignore `factory_status`; OFF is the Director's call.
  - Push with `git push origin <branch>` (no `-u`), and pass `--repo <owner/repo>` to `gh`.
  - Never wait for input: use step 4's resolution order and log `Ruling:` lines, or return `blocked: <question>`.
  - Never write `state.json`, `FACTORY.md`, `dashboard.html` or the tracker.
  - End with a report: item id, branch, worktree path, status (`done` or `blocked: <reason>`), commits, test evidence, final-review verdict, PR URL, follow-ups.
- **Item already started** (its branch exists from an interrupted run, with no PR; find it with `git branch --list 'factory/<name>/<item-id>-*'`): if a worktree still has that branch checked out, send the worker there without isolation; otherwise send it isolated and have it `git switch <branch>` (never a second branch). Either way it skips tasks already in `git log`.
- **Collect and refill:** as each worker returns, the Director records its branch, worktree, status and PR in `state.json` and the dashboard, files its follow-ups with `tracker.create`, then fetches and dispatches the next ready item. A `blocked` worker counts as finished, and its worktree is kept.
- **`factory_status` OFF:** the Director stops dispatching; workers in flight finish their item.""",
'capture_learnings': PB + r"""- Workers name learnings `project-knowhow/<topic>-<item-id>.md`, so parallel PRs never add the same file.""",
'verify_and_open_pr': PB + r"""- Each worker runs this step for its own item, through the PR and the CI loop, then returns its report. The Director, not the worker, runs `tracker.comment`, updates `FACTORY.md`, `state.json` and the dashboard, and refills (step 5).""",
'report_results': PB + r"""- Also delete local `worktree-agent-*` branches left by native isolation that have no commits beyond `origin/<base>` and aren't checked out in any worktree.""",
}

CRITIC = ("Product critic: end-user review of the whole product (end of run)", r"""**Inputs:** `FACTORY.md` (target end user and tenets), the design spec, `state.json`, this run's factory PRs with their CUJ screenshots, and `origin/<base>`.

**What it does:**
- At the end of the run, before the report, a fresh critic plays the target end user and judges the whole product against the human's tenets: do the pieces connect, and would people adopt it?
- Gives the human at most 10 lines: on track or not, where it falls short, and what to consider next.
- Files at most 3 evidence-backed fixes for tenet violations, for the next run; new ideas go to the human only.

**Outputs:** `.factory/<name>/critic.md` for the report, plus up to 3 `ai-critic` items (or `skipped (nothing new since last critique)`).

**Details:**
- **Agent file:** if `.claude/agents/<name>-critic.md` is missing, write it once from `FACTORY.md` (frontmatter `name: <name>-critic`, `description`, `model: opus`, `tools: Read, Grep, Glob, Bash`; body: the end user, the tenets, and at most 7 checkable rules derived only from them) and add it to `.git/info/exclude`. After that, only the human edits it.
- **Run:** spawn a fresh, read-only `Agent(model="opus")` with that file's body as the brief, plus the inputs above (agent files may only load at session start, so don't rely on calling it by name). The critic only returns text; the Director does all filing and writes `critic.md`.
- **Skip** when no factory PR was opened since `critic.md` was last written and `origin/<base>` still equals its `base_sha`.
- **Evidence:** walk up to 3 core journeys in the real running artifact on `origin/<base>`, as `FACTORY.md` describes (ephemeral ports, tear down after); use this run's open PRs and their screenshots for what is coming. If nothing is built yet, review only the spec and queue and give ideas, no filed fixes. Judge whole-product fit and adoption, not code defects (steps 7 and 8 cover those). Each point cites a tenet and evidence (screenshot, path, URL, PR or spec line), or is dropped.
- **Format (at most 10 lines):** line 1 is `<on track | at risk | off track> for <end user>`; then up to 3 shortcomings, up to 3 filed fixes (links) and up to 3 ideas. Overwrite `critic.md` with it, plus `base_sha`.
- **Filing:** `tracker.create` (step 3), label `ai-critic` (GitHub: `gh label create ai-critic --force`), deduped against open items, never re-filing an item the human closed. Don't start them this run, even in watch mode (watch ignores open `ai-critic` items); the next run queues them after human-sourced items. A fix that depends on an open PR references it, so step 3 defers it as `waiting-on <PR>`.
- **Watch mode:** also run this step whenever the queue empties, before `IDLE — WATCHING`; the skip rule prevents repeats.
- **Never:** edit specs, plans or `FACTORY.md`; reorder or drop human items; block or change PRs; wait for input; run per item or batch.""")
CRITIC_PAR = "\n- **Parallel:** the Director runs it after every worker has finished; workers never run it, and worker briefs don't change."

ORDER = ['preflight_and_init','director_interview_and_spec_gate','harness_and_pull_issues','plan_and_design','execute_tdd_and_cuj','capture_learnings','verify_and_open_pr','expert_review_panel','report_results']

RUN_INPUTS = ("Required input: the target repo (owner/repo or local path). Optional: factory name (default: repo slug); Databricks CLI profile (asked for if not given; optional deploy profile); tracker (`github`, `jira` via key, JQL or project, or `prompt`; default from `FACTORY.md`, else asked); issue filters; PR style (ready or draft); expert panel on or off (default P0/P1, 3 per expert){par}; watch mode. "
              "Needs: the Superpowers plugin, Databricks CLI ≥ 1.31.0 with an authenticated profile and Genie, `gh` with push access to the repo, and the Jira MCP for Jira.")
CORE = ("{name}: turns work items into reviewed PRs{how}. The Director (the main Claude Code session, with Superpowers) interviews you once and clears an Opus READY gate on the design. "
        "Then, per item, it plans, builds with strict TDD in its own git worktree, verifies in the real running artifact, captures learnings, runs an un-anchored final review and secret scan, opens a PR, and fixes CI failures it caused. "
        "On resume it first handles review comments on its open PRs. It never merges without your approval and never pushes to the default branch. Optional: an expert panel after a milestone files capped P0/P1 items.{extra}")
PAR_TXT = " Parallel: steps 5–7 run for up to N unblocked, file-disjoint items at once, each in its own worktree; N = min(`parallel`, max(1, floor(vCPUs/2))), and is 1 while the harness files aren't on the base branch or the Director isn't in the repo's main checkout. Only the Director writes factory state. `parallel: 1` (the default) behaves like Base."
CRIT_TXT = " Step 9 is a product critic at the end of each run (and whenever the queue empties in watch mode): an Opus agent plays your target end user, judges the whole product against your tenets in at most 10 lines, and files up to 3 `ai-critic` fixes. It only advises; its fixes wait for the next run."

def build(name, parallel, critic):
    steps=[]
    for sid in ORDER:
        nm, g = S[sid]
        if parallel and sid in PAR: g = g + PAR[sid]
        steps.append({'id':sid,'name':nm,'goal':g,'depends_on':[] if not steps else [steps[-1]['id']]})
    if critic:
        by={s['id']:s for s in steps}
        def rep(sid,o,n,cnt=1):
            g=by[sid]['goal']; assert g.count(o)==cnt,(sid,o); by[sid]['goal']=g.replace(o,n)
        rep('director_interview_and_spec_gate','project context, tenets, required skills','project context, tenets (including the target end user and what would make them adopt it), required skills')
        rep('director_interview_and_spec_gate','steps 3–9 use it','steps 3–10 use it')
        rep('harness_and_pull_issues','(used by steps 3–9)','(used by steps 3–10)')
        rep('harness_and_pull_issues','writes the ordered queue to `state.json`.','writes the ordered queue to `state.json`, with open `ai-critic` items after human-sourced items.')
        rep('report_results','expert-review items and reports, and blocked','expert-review items and reports, the critic\'s `critic.md`, and blocked')
        rep('report_results','expert-panel items and reports; active','expert-panel items and reports; the critic\'s verdict and `ai-critic` items; active')
        nm,g=CRITIC
        crit={'id':'product_critic','name':nm,'goal':g+(CRITIC_PAR if parallel else ''),'depends_on':['expert_review_panel']}
        steps.insert(8,crit)
        steps[-1]['depends_on']=['product_critic']
    how = ", one item at a time" if not parallel else ", running independent items in parallel when `parallel` > 1"
    desc = CORE.format(name=name, how=how, extra=(PAR_TXT if parallel else '')+(CRIT_TXT if critic else '')) + " " + RUN_INPUTS.format(par="; `parallel` (default 1; `auto` = the cap)" if parallel else "")
    return desc, steps

files = {'partyfact-base.workflow.json':('PartyFact (Base)',False,False),
         'partyfact-parallel.workflow.json':('PartyFact Parallel',True,False),
         'partyfact-critic.workflow.json':('PartyFact Critic',False,True),
         'partyfact-critic-parallel.workflow.json':('PartyFact Critic Parallel',True,True)}
for f,(name,par,crit) in files.items():
    old=json.load(open(W+f))
    desc,steps=build(name,par,crit)
    assert len(desc)<=2000, (f,len(desc))
    out={'_export':old['_export'],'name':name,'description':desc,'steps':steps}
    json.dump(out, open(W+f,'w'), indent=2, ensure_ascii=False)
    os_=[{'id':s['id'],'name':s['name'],'goal':s['goal'],'depends_on':s['depends_on']} for s in old['steps']]
    nb=len(json.dumps(steps,ensure_ascii=False).encode()); ob=len(json.dumps(os_,ensure_ascii=False).encode())
    print(f"{f:42s} desc {len(old['description'])}->{len(desc)}  plan bytes {ob}->{nb} ({100*nb//ob}%)  ids same: {[s['id'] for s in steps]==[s['id'] for s in old['steps']]}")
