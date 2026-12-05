---
name: code-review
description: Reviewing code changes.
---
1. Check correctness first: logic errors, edge cases, error handling, off-by-one, null/empty input.
2. Then security, then performance, then readability and consistency with the codebase.
3. For each issue give the file and line, what is wrong, why it matters, and a concrete fix.
4. Label each issue: blocker / should fix / nit. Do not block on style preferences.
5. Note what is done well, and end with a verdict: approve / approve with changes / request changes.
