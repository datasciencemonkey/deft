# DEFT: Databricks Enterprise Factory Templates

DEFT holds two **PartyFact** [Omnigent](https://isaac.databricks.com) workflow templates for Claude Code on your Arca. A Director session plans each work item, builds it with strict TDD in an isolated git worktree, checks it in the real running app, and opens a PR. **It never auto-merges.**

| File | What it is |
|---|---|
| [`getting-started.html`](https://datasciencemonkey.github.io/deft/getting-started.html) | **Start here, [read it online](https://datasciencemonkey.github.io/deft/getting-started.html).** Installs, setup, running and cloning, with diagrams |
| [`workflows/partyfact-base.workflow.json`](workflows/partyfact-base.workflow.json) | **PartyFact (Base):** 9 gated steps, one item at a time |
| [`workflows/partyfact-parallel.workflow.json`](workflows/partyfact-parallel.workflow.json) | **PartyFact Parallel:** the same steps, but build → PR runs for up to floor(vCPUs/2) items at once |

## Quick start

1. **Install** the Omnigent host (`isaac omni start`), the Superpowers plugin (`/plugin install superpowers@anthropic-plugin-directory`), Databricks CLI ≥ 1.31.0, and the GitHub CLI (`gh auth login`).
2. **Import** both templates. In an Omnigent session (`isaac omni claude`), send:
   > Read `workflows/partyfact-base.workflow.json` and save it as my workflow with `sys_workflow_save`, using its name, description and steps verbatim. Don't run it.

   Then do the same for `partyfact-parallel.workflow.json`.
3. **Run** it from your repo:
   > Run the PartyFact (Base) workflow. Factory `<name>`, repo `<owner>/<repo>`, profile `logfood`, tracker `github`.

The full steps are in the [getting-started guide](https://datasciencemonkey.github.io/deft/getting-started.html).

## FAQ

**Which template should I start with?**
Base. Switch to Parallel once your repo has several independent items queued.

**How do I run three items at once?**
Use PartyFact Parallel and add `parallel: 3` to the run request, or set it in `.factory/<name>/FACTORY.md`. `auto` uses the cap, floor(vCPUs/2), which is 4 on an 8-vCPU Arca.

**Why did I get fewer workers than I asked for?**
- **First run:** it stays at 1 until `AGENTS.md`, `.gitignore` and `project-knowhow/README.md` are on main.
- **Overlap:** items that touch the same files, or share a deploy target, port or database, wait for a later batch.
- **Wrong folder:** the Director isn't running in the repo's main checkout.

**Does it ever merge or push to main?**
No. It pushes feature branches and opens PRs. You review and merge.

**How do I pause it?**
Type `factory off`, and `factory on` to resume.
- **Base:** finishes its current commit, then stops.
- **Parallel:** stops starting new items; running workers finish theirs.

**Why can't I see a teammate's workflow in Omnigent?**
Workflow sharing is off on isaac.databricks.com. Everyone imports the JSON (Quick start, step 2). If you get `name_taken`, save it under a new name.

**My GitHub account or Databricks' (EMU) account?**
Either one, chosen per repo. On an Arca, plain `github.com` is always your EMU `_data` account. For a personal account, use the `github.com-ghec` SSH alias.

**Superpowers or oh-my-claudecode?**
The templates use Superpowers skills, so install it. oh-my-claudecode is optional and would need your own clone of the workflow.

**Where does the factory keep its state?**
In `.factory/<name>/` in your repo: `FACTORY.md`, `state.json` and `dashboard.html`. It's git-ignored and never committed.

**How do I customize it?**
- Save a copy under a new name; don't edit the original.
- Keep the step ids, and add new steps with `depends_on`.
- Put project-specific rules in `FACTORY.md`, not the workflow.
- Limits: description ≤ 2,000 characters, ≤ 100 steps.

**Does it work on Arclets?**
It was built and tested on a Classic Arca. On a new Arclet, reinstall the Superpowers plugin, because the plugin files don't sync.

**My Arca shut down overnight.**
Arcas stop after 60 minutes idle. Run `arca extend overnight` or `arca extend workweek` **on your Mac**. An instance lasts at most 7 days.

## License

[MIT](LICENSE)
