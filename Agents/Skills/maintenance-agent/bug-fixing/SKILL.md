---
name: bug-fixing
description: Fixing bugs, updating dependencies, or refactoring existing code.
---
1. Reproduce the bug first and record the exact steps and error.
2. Find the root cause; do not just suppress the symptom.
3. Write a test that fails because of the bug, fix it, and confirm the test passes.
4. Keep the change as small as possible; do not mix unrelated refactors into a fix.
5. Update dependencies one at a time and run the tests after each.
6. Record what was broken, why, and how it was fixed.
