
from datetime import datetime
from pathlib import Path


DOCUMENT_TEMPLATES = {
    "PROGRESS.json": """{
  \"status\": \"not_started\",
  \"last_updated\": null,
  \"latest_request\": null,
  \"latest_response\": null,
  \"history\": []
}
""",
    "PROJECT_BRIEF.md": """# Project Brief

## Overview
Not captured yet.

## Objectives
Not captured yet.

## Scope
Not captured yet.
""",
    "REQUIREMENTS.md": """# Requirements

## Functional requirements
Not captured yet.

## Non-functional requirements
Not captured yet.
""",
    "USER_STORIES.md": """# User Stories

## Stories and acceptance criteria
Not captured yet.
""",
    "TECHNICAL_SPEC.md": """# Technical Specification

## Approved technology stack
No technology decisions have been approved yet.

## Architecture
Not captured yet.
""",
    "PROJECT_PLAN.md": """# Project Plan

## Milestones, tasks, and sprints
Not captured yet.
""",
    "DECISIONS.md": """# Project Decisions

| Date | Decision | Rationale |
| --- | --- | --- |
""",
    "MEETING_MINUTES.md": """# Meeting Minutes

""",
}

class DocumentationTools:

    def __init__(self, project_path):
        self.project_path = Path(project_path)
        self.project_path.mkdir(
            parents=True,
            exist_ok=True
        )

    def ensure_documents(self):
        created = []
        for filename, template in DOCUMENT_TEMPLATES.items():
            path = self._document_path(filename)
            if path.exists():
                continue
            path.write_text(template, encoding="utf-8")
            created.append(filename)
        return created

    def _document_path(self, filename):
        if filename not in DOCUMENT_TEMPLATES:
            raise ValueError(f"Unsupported project document: {filename}")
        return self.project_path / filename

    def create_document(self, filename, content):
        path = self._document_path(filename)
        path.write_text(content, encoding="utf-8")
        return f"Document created: {filename}"

    def read_document(self, filename):
        path = self._document_path(filename)

        if not path.exists():
            return f"Document not found: {filename}"

        return path.read_text(encoding="utf-8")

    def update_document(self, filename, content):
        return self.create_document(filename, content)

    def record_meeting_minutes(self, user_message, project_manager_response):
        path = self._document_path("MEETING_MINUTES.md")
        if not path.exists():
            path.write_text(
                DOCUMENT_TEMPLATES["MEETING_MINUTES.md"],
                encoding="utf-8",
            )

        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        entry = (
            f"\n## {timestamp}\n\n"
            "### User\n\n"
            f"{user_message.strip()}\n\n"
            "### Project Manager\n\n"
            f"{project_manager_response.strip()}\n"
        )

        with path.open("a", encoding="utf-8") as minutes:
            minutes.write(entry)

        return "Meeting minutes updated: MEETING_MINUTES.md"

    def update_progress(self, user_message, project_manager_response, status="in_progress", planned_agents=None):
        """Maintain the machine-readable project progress record."""
        import json
        from datetime import timezone

        path = self._document_path("PROGRESS.json")
        self.ensure_documents()
        try:
            progress = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            progress = {"status": "not_started", "history": []}

        timestamp = datetime.now(timezone.utc).astimezone().isoformat()
        progress.update({
            "status": status,
            "last_updated": timestamp,
            "latest_request": user_message.strip(),
            "latest_response": project_manager_response.strip(),
        })
        if planned_agents is not None:
            progress["planned_agents"] = planned_agents
        progress.setdefault("history", []).append({
            "timestamp": timestamp,
            "status": status,
            "request": user_message.strip(),
            "response": project_manager_response.strip(),
        })
        path.write_text(json.dumps(progress, indent=2, ensure_ascii=False), encoding="utf-8")
        return "Progress updated: PROGRESS.json"
