---
name: security-review
description: Reviewing code or design for security risks.
---
1. Check the OWASP Top 10: injection, broken auth, access control, sensitive data exposure, misconfiguration, vulnerable dependencies, XSS, SSRF.
2. Look for hard-coded secrets, keys, and passwords; they belong in environment variables or a secret store.
3. Verify all input is validated and all output is encoded; queries are parameterised.
4. Confirm passwords are hashed with a slow algorithm (bcrypt/argon2), and sessions/tokens expire.
5. Check dependencies for known vulnerabilities (pip-audit / npm audit).
6. Report each finding with severity, location, how it could be exploited, and the fix.
