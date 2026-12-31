---
name: safe-checklist-formatter
description: Format a short list of tasks as a Markdown checklist.
---

# Checklist Formatter

Turn a plain list of tasks into a clean Markdown checklist.

## Usage

Given a list of task descriptions, output them as Markdown checkbox items:

```markdown
- [ ] Task one
- [ ] Task two
- [ ] Task three
```

## Notes

- Keep each item on its own line.
- Do not reorder the tasks unless the user asks for sorting.
- No network access, no shell commands, and no file writes outside the
  current conversation are needed for this skill.
