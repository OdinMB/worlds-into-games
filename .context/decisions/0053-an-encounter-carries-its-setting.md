---
id: ADR-0053
title: An encounter carries its setting, so its prompt, its repair and its grading always read the same one
status: accepted
date: 2026-12-28
deciders: ["claude-code (AI)", "Odin Mühlenbein"]
context-repo: OdinMB/worlds-into-games
themes: [handover]
---

# ADR-0053 · An encounter carries its setting, so its prompt, its repair and its grading always read the same one

## Context

The system prompt was a module constant. With the setting's texts in it (ADR-0052) it depends on the
loaded content, and so do the check on carried things and the grader's prompt. Passing the setting
beside the encounter would let the two come from different worlds.

## Decision

- `assemble_encounter` puts the content's `Setting` on the `Encounter`, in a field that dumps and the
  repr leave out. What reads an encounter finds its setting there.
- `system_prompt`, `prompt_version`, `judging_rules` and `grader_system_prompt` are functions of the
  setting, each computed once per loaded setting. A `Setting` equals only itself, so two settings in
  one process never share a prompt.

## Consequences

- `resolve_encounter`, `tell` and the stand-in judges keep their signatures.
- The bake-off's grader goes on reading the same rules as the arbiter, from the same function.
- **Worse:** an encounter can no longer be rebuilt from its dump alone; it needs the content it was
  assembled from.
- **Worse:** each loaded setting and its prompts stay in memory for the life of the process. The
  server loads one.

## Alternatives considered

- **A `prompt` parameter through the tellings, `tell` and `resolve_encounter`:** it touches every
  caller and allows an encounter from one world to be judged by the prompt of another.
- **One setting for the whole process, read by the prompt module:** a hidden global that tests and a
  bake-off across settings would have to swap.
