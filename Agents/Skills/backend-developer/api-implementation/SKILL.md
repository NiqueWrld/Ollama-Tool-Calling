---
name: api-implementation
description: Building or changing server code, APIs, or business logic.
---
1. Read the existing code and closest template first; follow its structure, naming, and libraries.
2. Validate all input at the boundary; return clear error messages and correct HTTP status codes (400 bad input, 404 missing, 409 conflict, 500 only for real server faults).
3. Never hard-code secrets; read them from environment variables or config files, and keep .env out of version control.
4. Use parameterised queries; never build SQL with string formatting.
5. Keep functions small; separate routes, business logic, and data access.
6. Add or update tests for every endpoint you touch (success case + at least one failure case), then run them.
7. List new dependencies in requirements.txt (or package.json) with versions.
8. Before reporting done, run the program the way the client will (e.g. the command in your README) and confirm the output is correct.
