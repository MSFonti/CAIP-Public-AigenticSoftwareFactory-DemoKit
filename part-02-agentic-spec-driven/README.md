# Starter Kit – Part 2: Agents and spec-driven architecture

Part 2 · The AI-Driven Software Factory on Microsoft · Starter Kit
Status: illustrative sample – verify against current documentation (checked 2026-12-09). Provided as is, without warranty.

## Purpose

This kit lets one product team work spec-first with coding agents on GitHub, the way DaedalusForge's team "Scheduling" does in Part 2 of the series:

1. A short **constitution** and **architecture inputs** (ADRs, contracts, non-functional requirements) that every agent reads.
2. A **spec** with acceptance-criterion IDs (AC-1, AC-2, …), approved by pull request – the human decision on intent (H1).
3. A **plan** and **tasks**, so that one agent session produces one reviewable pull request.
4. The **Copilot cloud agent** proposes the change at autonomy level A1 (own branch, draft pull request).
5. A required check, **`ac-coverage`**, proves that every acceptance criterion has a test that names it.
6. A **ruleset** on `main` makes sure a code owner who did not request the change merges it (H2) – no bypass, also not for agents.
7. An enterprise **MCP allowlist** limits which tools agents can reach from Copilot clients.

The worked example is feature `014-maintenance-threshold-alerts` of the fictional repository `daedalusforge/assetops-scheduling`. DaedalusForge and all names are fictional.

## Prerequisites

- GitHub Enterprise Cloud with Copilot Business or Copilot Enterprise; Copilot cloud agent and Copilot code review enabled by policy for the pilot repository.
- Repository admin rights (rulesets) and enterprise owner rights (managed settings) – or the people who hold them.
- Python 3.10 or later for the check and the example tests (standard library only).
- Optional: GitHub Spec Kit (`uv tool install specify-cli --from git+https://github.com/github/spec-kit.git@v1.4.9`, release checked 2026-12-09) if you want the Spec Kit commands to drive spec, plan and tasks.
- A `CODEOWNERS` file that makes the product owner own `specs/` and the tech leads own code, instructions and the constitution (an example is in the deep dive, Example 2).

## Files

| File | What it does | Guideline IDs | Used in example |
|---|---|---|---|
| `.specify/memory/constitution.md` | Eight non-negotiable principles for the repository; read by every agent | G-L4-4, G-L4-1, G-L6-6 | 1 |
| `templates/spec-template.md` | Spec template: Spec Kit structure plus AC IDs, status line and architecture inputs | G-L4-1, G-L4-4, G-L4-5 | 1 |
| `templates/plan-template.md` | Plan template with constitution check, cited ADRs and an AC-to-test table | G-L4-4, G-L5-3 | 1 |
| `templates/tasks-template.md` | Task list template: one task per agent session, tagged with AC IDs | G-L4-1, G-L5-3, G-A5 | 1 |
| `docs/adr/adr-template.md` | Architecture decision record with machine-readable front matter | G-L4-4 | 2 |
| `specs/014-maintenance-threshold-alerts/spec.md` | Worked example: approved and implemented spec with AC-1 to AC-4 | G-L4-1, G-L6-6 | 1, 5 |
| `tests/test_threshold_alerts.py` | Five stand-alone acceptance tests with `covers: AC-n` annotations | G-L6-6 | 5 |
| `.github/copilot-instructions.md` | Repository instructions for Copilot chat, cloud agent and code review | G-L4-2, G-L6-3 | 3 |
| `AGENTS.md` | Working agreement for every coding agent: inputs, scope, pull request evidence | G-L4-2, G-L5-1, G-L5-3 | 3 |
| `scripts/check_ac_coverage.py` | The coverage gate: parses AC IDs from specs and annotations from tests, fails on gaps | G-L6-6 | 5 |
| `.github/workflows/ac-coverage.yml` | Runs the gate and the acceptance tests on every pull request as check `ac-coverage` | G-L6-6, G-L6-1 | 4 |
| `rulesets/main-branch-ruleset.json` | Repository ruleset for `main` (REST API body): code-owner review, required checks, CodeQL, Copilot review, no bypass | G-L6-1, G-L6-3, G-A2 | 6 |
| `enterprise/copilot/managed-settings.json` | Enterprise MCP allowlist and denylist (`allowedMcpServers`, `deniedMcpServers`) | G-L4-3 | 7 |

JSON files carry no comments. `rulesets/main-branch-ruleset.json` is the request body for `POST /repos/{owner}/{repo}/rulesets`. `enterprise/copilot/managed-settings.json` goes to `copilot/managed-settings.json` in the enterprise's `.github-private` repository.

## How to use

1. **Copy the context files** into the pilot repository: `.specify/memory/constitution.md`, `.github/copilot-instructions.md`, `AGENTS.md`, `templates/`, `docs/adr/adr-template.md`. Adapt names, paths and commands; keep the constitution under ten principles.
2. **Add `CODEOWNERS`** so that `specs/` needs the product owner and code needs a code owner (deep dive, Example 2).
3. **Write the first spec** from `templates/spec-template.md` in `specs/<NNN-feature>/spec.md` with `**Status**: Draft`. Open a pull request. When review comments are resolved, set `**Status**: Approved`; the product owner's approval of that pull request is H1.
4. **Add plan and tasks** from the templates. One task per agent session.
5. **Add the gate**: copy `scripts/check_ac_coverage.py` and `.github/workflows/ac-coverage.yml`; pin the actions to full commit SHAs. Open a test pull request and confirm the check name `ac-coverage` appears.
6. **Apply the ruleset**, first as `"enforcement": "evaluate"` if your plan supports it, then `"active"`:
   `gh api --method POST repos/<owner>/<repo>/rulesets --input rulesets/main-branch-ruleset.json`
   Adjust the required check names to the names your jobs actually report (`build-test` is a placeholder for your build job).
7. **Assign a task issue to Copilot.** A developer assigns the issue; a different code owner reviews and merges.
8. **Publish the MCP allowlist** (enterprise owner): replace `<pinned-version>`, commit `managed-settings.json` to `copilot/managed-settings.json` in `.github-private`, and check the effect in VS Code and Copilot CLI.

## Verify

- Run the example locally from the kit folder:
  - `python3 -m unittest discover -s tests -v` → 5 tests, `OK`.
  - `python3 scripts/check_ac_coverage.py --specs specs --tests tests` → `Acceptance criteria covered by tests: 4 of 4; pending: 0; findings: 0`, exit code 0.
  - Delete the line `# covers: AC-4` in the test file and run the check again → `MISSING … AC-4`, an `::error` annotation and exit code 1.
- In GitHub: a pull request that removes the AC-4 test cannot be merged; the merge box lists `ac-coverage` as failing.
- `gh api repos/<owner>/<repo>/rulesets` lists `assetops-scheduling-main` with `"bypass_actors": []`; rule insights show no merge by an agent.
- In VS Code or Copilot CLI, an MCP server that is not on the allowlist does not start.

## Map into factory-baseline

| Kit file | Suggested path in `daedalusforge/factory-baseline` |
|---|---|
| `.specify/memory/constitution.md` | `templates/repo-golden-path/.specify/memory/constitution.md` |
| `templates/spec-template.md`, `plan-template.md`, `tasks-template.md` | `templates/spec-kit-preset/` |
| `docs/adr/adr-template.md` | `templates/repo-golden-path/docs/adr/adr-template.md` |
| `.github/copilot-instructions.md`, `AGENTS.md` | `templates/repo-golden-path/` (same relative paths) |
| `scripts/check_ac_coverage.py` | `tools/gates/check_ac_coverage.py` (versioned, consumed by the reusable workflow) |
| `.github/workflows/ac-coverage.yml` | `.github/workflows/reusable-ac-coverage.yml` (called from product repositories) |
| `rulesets/main-branch-ruleset.json` | `policies/github/rulesets/main-branch-ruleset.json` (applied by the baseline pipeline, drift-checked) |
| `enterprise/copilot/managed-settings.json` | `policies/copilot/managed-settings.json` (synchronised to `.github-private/copilot/managed-settings.json`) |
| `specs/014-…/spec.md`, `tests/test_threshold_alerts.py` | `examples/spec-driven/` (training material, not deployed) |

## Disclaimer

Dates in the sample files are illustrative values around the status date. The DaedalusForge story in the articles counts in programme months instead (M0 = programme start), so the two are not meant to line up.

Illustrative sample for the blog series "The AI-Driven Software Factory on Microsoft" by Patrick Fontana. Not an official Microsoft or GitHub publication. Provided as is, without warranty. Product features, API fields and statuses change – verify against the current GitHub and Microsoft documentation before use (checked 2026-12-09). Items to verify in particular: the `copilot_code_review` rule type and its parameters in the rulesets REST API; whether the MCP allowlist also applies to Copilot cloud agent sessions in your configuration (GitHub Docs state it does not cover MCP servers defined in custom agent profiles – control those through the agent firewall); the Spec Kit constitution path for your Spec Kit version. DaedalusForge and all partner and customer names are fictional.
