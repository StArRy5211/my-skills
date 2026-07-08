---
name: using-superpowers
description: Use only when the user explicitly asks to use Superpowers itself, asks how Superpowers skills should be used, or invokes $superpowers:using-superpowers / $using-superpowers. Do not use at conversation start implicitly.
---

# Using Superpowers Manually

This is a locally customized manual-trigger copy of Superpowers.

## Activation Rule

Only use Superpowers skills when the current user message explicitly does one of these:

- Asks to use Superpowers.
- Names a Superpowers skill, such as `$superpowers:brainstorming`.
- Asks about configuring, maintaining, or explaining Superpowers.

Do not use Superpowers skills because a task merely resembles planning, debugging, TDD, verification, code review, or implementation work.

## Skill Selection

When the user explicitly requests Superpowers for a task, choose the smallest relevant set of Superpowers skills. If the user names one specific skill, load only that skill unless they ask for a broader workflow.

## Instruction Priority

User and project instructions override Superpowers. If a user says not to use Superpowers, do not use it.

## Platform Notes

Use the platform's normal skill invocation mechanism. In Codex, skills may appear as `$superpowers:<skill-name>` or as vendor-provided skills from this local package.
