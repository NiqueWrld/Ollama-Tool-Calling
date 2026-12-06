---
name: test-planning
description: Testing a feature or reviewing whether work meets requirements.
---
1. Turn each requirement into testable acceptance criteria before testing.
2. Cover: happy path, invalid input, empty/boundary values, permissions/auth, and error handling.
3. Write automated tests where possible (pytest / the project's runner) and run them; record pass/fail counts.
4. For each bug give: steps to reproduce, expected vs actual result, severity, and the file or endpoint involved.
5. Re-test after fixes and confirm the original failing case now passes.
6. Finish with a verdict: ready / ready with known issues / not ready, and why.
7. Passing unit tests is not proof it works. Run the program exactly as a user would (the README's commands, the CLI with real arguments, the server and an endpoint) and compare the real output with the requirement. If the entry point does nothing useful, the verdict is "not ready".
