Every user message goes to the Project Manager first. The Project Manager
handles greetings, simple questions, and project-status questions directly.
For work that needs specialist input, the Project Manager coordinates this
team workflow and then responds to the user:

```text
USER
  |
  v
PROJECT MANAGER (decides whether specialists are needed)
  | direct response                         | specialist work
  v                                         v
USER                              BUSINESS ANALYST
                                            (requirements)
                                               |
                                               v
                                        PRODUCT OWNER
                                               |
                                               v
                                        SYSTEM ARCHITECT
                                               |
                                               v
                              DEVELOPMENT TEAM (frontend, backend,
                                       database, and QA)
                                               |
                                               v
                                        PROJECT MANAGER
                                               |
                                               v
                                             USER
```