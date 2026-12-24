# DEFT: Databricks Enterprise Factory Templates

DEFT has four PartyFact [Omnigent](https://github.com/omnigent-ai/omnigent) workflow templates for running an AI software factory with Claude Code on your VM (where you run your coding agent session). A Director session plans each work item, builds it with strict TDD in its own git worktree, checks it in the running app, and opens a PR. It never auto-merges.

| File | What it is |
|---|---|
| [`index.html`](https://datasciencemonkey.github.io/deft/) | The homepage ([open it](https://datasciencemonkey.github.io/deft/)): a 90-second teaser video, what DEFT adds and what each factory is good for. |
| [`video/deft-teaser.mp4`](https://datasciencemonkey.github.io/deft/#watch) | The 90-second teaser, narrated and captioned ([watch it](https://datasciencemonkey.github.io/deft/#watch)). |
| [`audio/deft-overview.mp3`](https://datasciencemonkey.github.io/deft/audio/deft-overview.mp3) | A 6-minute audio overview of DEFT. |
| [`getting-started.html`](https://datasciencemonkey.github.io/deft/getting-started.html) | The guide ([read it online](https://datasciencemonkey.github.io/deft/getting-started.html)): installs, setup, running and cloning. |
| [`workflows/partyfact-base.workflow.json`](workflows/partyfact-base.workflow.json) | PartyFact (Base): 9 gated steps, one item at a time. |
| [`workflows/partyfact-parallel.workflow.json`](workflows/partyfact-parallel.workflow.json) | PartyFact Parallel: the same steps, but build → PR runs for up to floor(vCPUs/2) items at once. |
| [`workflows/partyfact-critic.workflow.json`](workflows/partyfact-critic.workflow.json) | PartyFact Critic: Base plus a product critic at the end of each run (step 9, before the report). |
| [`workflows/partyfact-critic-parallel.workflow.json`](workflows/partyfact-critic-parallel.workflow.json) | PartyFact Critic Parallel: Parallel plus the same end-of-run product critic. |
| [`scripts/build_workflows.py`](scripts/build_workflows.py) | Builds the four workflow files from one shared text. To change a workflow, edit this and run it. |

## Quick start

1. Install [Omnigent](https://github.com/omnigent-ai/omnigent#quick-start) 0.27 or newer and start it (`omnigent start`). Then install the Superpowers plugin (`/plugin install superpowers@claude-plugins-official`), Databricks CLI ≥ 1.31.0, and the GitHub CLI (`gh auth login`). If your company already runs Omnigent, use its setup and start commands instead.
2. Import the templates you want. From your clone of this repo, open an Omnigent session (`omnigent claude`) and send:
   > Read `workflows/partyfact-base.workflow.json` and save it as my workflow with `sys_workflow_save`, using its name, description and steps verbatim. Don't run it.

   Then do the same for any other file in `workflows/`.
3. Run it from your repo:
   > Run the PartyFact (Base) workflow. Factory `<name>`, repo `<owner>/<repo>`, profile `<profile>`, tracker `github`.

The [getting-started guide](https://datasciencemonkey.github.io/deft/getting-started.html) has the full steps.

## FAQ

**Do you work at Databricks?**
Use [this repo](https://github.com/databricks-field-eng/partner-eng-sa/tree/main/projects/deft) instead. It has the same workflows with the internal setup steps. The link only opens for Databricks employees with access.

**Where does it run?**
On your VM (where you run your coding agent session). It's a machine that stays up between sessions, with your repos, CLI logins and Claude Code on it, and the factory's Director runs there. Keep it running while the factory works.

**Which template should I start with?**
Base. Move to Parallel once you have several independent items queued. For an end-user check at the end of each run, use the Critic version of either.

**What does the product critic do?**
It's in PartyFact Critic and PartyFact Critic Parallel only. At the end of each run, just before the report, an Opus agent plays your target end user and judges the whole product against the tenets you gave in the interview. You get 10 lines at most: a verdict (on track, at risk or off track), then up to 3 shortcomings, up to 3 filed fixes and up to 3 ideas. Fixes are labelled `ai-critic` and picked up on the next run, after your own items. It only advises. It never edits specs or plans, reorders your items or blocks a PR. Its rules live in `.claude/agents/<name>-critic.md`, and you can edit them.

**How do I run three items at once?**
Use Parallel (or Critic Parallel) and add `parallel: 3` to the run request, or put it in `.factory/<name>/FACTORY.md`. `auto` uses the cap, floor(vCPUs/2), which is 4 on an 8-vCPU VM.

**Why did I get fewer workers than I asked for?**
Usually one of these:
- It's your first run. It stays at 1 until `AGENTS.md`, `.gitignore` and `project-knowhow/README.md` are on main.
- Items overlap. Ones that touch the same files, or share a deploy target, port or database, wait for a later batch.
- The Director isn't running in the repo's main checkout.

**Does it ever merge or push to main?**
No. It pushes feature branches and opens PRs.

**How do I pause it?**
Type `factory off`, and `factory on` to resume. Base and Critic finish the current commit, then stop. Parallel and Critic Parallel stop starting new items; running workers finish theirs.

**Why can't I see a teammate's workflow in Omnigent?**
Saved workflows belong to the person who saved them. Import the JSON yourself (Quick start, step 2), or ask your teammate to share it if your Omnigent server has sharing turned on. If you get `name_taken`, save it under a new name.

**What if I have two GitHub accounts?**
Pick one per repo. Check which account plain `github.com` signs in as on your VM (`ssh -T git@github.com`), and set up a separate SSH host alias, such as `github.com-work`, for the other one.

**Superpowers or oh-my-claudecode?**
The templates use Superpowers skills, so install it. oh-my-claudecode is optional and needs your own clone of the workflow.

**Where does the factory keep its state?**
In `.factory/<name>/` in your repo: `FACTORY.md`, `state.json` and `dashboard.html`, plus `critic.md` in the Critic versions. It's git-ignored and never committed. The critic's rules file, `.claude/agents/<name>-critic.md`, is kept out of git too.

**How do I customize it?**
Save a copy under a new name instead of editing the original. Keep the step ids, and add steps with `depends_on`. Put project-specific rules in `FACTORY.md`, not the workflow. Limits: description ≤ 2,000 characters, ≤ 100 steps.

**My VM shut down overnight. Why?**
Many dev VMs stop when they've been idle for a while. Keep yours running, or extend it, before a long run. If it does stop, rerun the workflow: the factory resumes from `.factory/<name>/`.

## What's next

This is the roadmap. None of it is built yet.

- **Send work to sandboxes and microVMs.** Right now Parallel runs every worker on one VM, so floor(vCPUs/2) caps it. The next step is to give each item its own disposable machine (such as a Databricks Sandbox microVM) through Omnigent's managed sessions. Then quota sets the limit instead of one box. This needs three things:
  - a worker version of the template that runs plan → build → PR for one item and never waits for input
  - remote claims, so two machines never pick up the same item
  - plugin setup on every new sandbox
- **Unattended runs.** Run a factory on a schedule as an Omnigent automation once the first interactive run has written `FACTORY.md`.
- **One view for every factory.** See, steer and pause all your factories from one place.

## License

[MIT](LICENSE)
