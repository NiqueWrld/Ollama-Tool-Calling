---
name: deployment-pipeline
description: Setting up builds, environments, CI/CD, or deployment.
---
1. Make builds reproducible: pinned dependency versions, a lock file, documented setup commands.
2. Keep configuration in environment variables; provide a .env.example, never commit real .env files.
3. CI should install, lint, test, and build on every change, and fail on errors.
4. Containerise with small images, a non-root user, and only needed ports exposed.
5. Add health checks, logging, and a documented rollback step.
