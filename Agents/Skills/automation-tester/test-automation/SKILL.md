---
name: test-automation
description: Writing or maintaining automated tests.
---
1. Follow the test pyramid: many unit tests, fewer integration tests, few end-to-end tests.
2. Each test checks one behaviour, has a descriptive name, and follows Arrange / Act / Assert.
3. Tests must be independent and repeatable: no shared state, no reliance on order, no real external services (mock them).
4. Use fixtures/factories for test data instead of copying setup.
5. Run the full suite and report counts; fix or report flaky tests, never silently skip them.
6. Cover the real entry point, not just internal functions: for a CLI, run it with real arguments (e.g. via subprocess) and assert on its output and exit code; for a web app, call the routes.
