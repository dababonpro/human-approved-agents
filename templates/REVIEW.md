# Review Instructions

*From the Human-Approved Agent Playbook by DababonPro IT Solutions, licensed under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Suggested credit if you adapt it: keep this line and note what you changed.*

These instructions guide any automated or agent-assisted pull request review in this repository. Replace each `[bracket]` before you commit this file.

Findings inform a human reviewer; they do not approve a pull request on their own. Branch protection still requires approval from a code owner.

## Passes

Run three passes on every pull request and tag each finding with its pass:

- **Bugs:** logic errors, broken edge cases, silent failures, and subtle regressions.
- **Security:** injection risks, authentication or permission gaps, secrets, or personal data in logs or error messages.
- **Compliance:** the change matches the agreed plan or the ticket linked to the current pull request, `AGENTS.md`, and `[project design rules]`.

## Important vs. nit

- Reserve **Important** for findings that would break behaviour, leak data, weaken a test or feature map, or breach a written policy.
- Style, naming, and minor refactors are **Nit**.

## Cap the nits

Report at most five nits per pull request. Summarise any remaining nits as a count so noise does not hide real defects.

## Do not report

- Generated files under `[generated folders, e.g. src/gen/]`.
- Anything CI already enforces (formatting, linting, type checks).

## Keep rules in step

- Flag when a change makes `AGENTS.md`, a skill, or `[features.toml]` out of date.
- When you catch the same mistake a second time, ask the author to add a rule to `AGENTS.md` or a deterministic check in the same pull request (see section 16 of the playbook). Only edit the branch yourself if a person explicitly authorises that change.

## Monthly tuning

Once a month, `[owner name or role]` rates a sample of findings, trims noisy rules, and records how often human reviewers overrode or dismissed the automated pass.
