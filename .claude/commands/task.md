---
description: Run the full task workflow (clarify -> spec/plan -> tests -> code -> verify)
argument-hint: <task description>
---
Task: $ARGUMENTS

Follow this workflow strictly, stopping at each gate:

1. **Clarify.** If needed, delegate code lookups to the `explorer` agent. Then ask the user clarifying questions (AskUserQuestion; max 4 at a time, with a recommended option). Do not proceed until requirements are unambiguous.
2. **Spec + plan.** Delegate to the `planner` agent with the clarified requirements. Show the user a short summary of `specs/NNN-slug/spec.md` and `plan.md`. **Gate: wait for approval.**
3. **Tests.** Delegate to `test-writer`. Confirm tests fail for the right reason.
4. **Code.** Delegate to `implementer`. Run independent steps in parallel only if they touch different files.
5. **Verify.** Re-run tests, lint, and type check yourself; report results honestly, including failures. Do not commit unless asked.

You (the main model) only coordinate: clarify, review, and report. Pass subagents file paths and decisions, not pasted file contents, to save tokens.
