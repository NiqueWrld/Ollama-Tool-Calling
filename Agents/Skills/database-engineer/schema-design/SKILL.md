---
name: schema-design
description: Designing tables, writing queries, or changing the database.
---
1. Model entities and relationships first; normalise to avoid duplicated data unless there is a measured reason not to.
2. Every table gets a primary key; add foreign keys, NOT NULL, UNIQUE, and CHECK constraints to enforce rules.
3. Add indexes for columns used in joins, filters, and sorting; avoid indexing everything.
4. Change schemas through migration scripts, never by hand; make them reversible where possible.
5. Use parameterised queries only; give least-privilege access to the app's database user.
6. Provide seed data for development and testing.
