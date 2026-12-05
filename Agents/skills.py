"""Load SKILL.md files and turn them into system-prompt text.

Layout:
    Agents/Skills/_shared/<skill>/SKILL.md     -> given to every agent
    Agents/Skills/<role-slug>/<skill>/SKILL.md -> given to one role

<role-slug> is the agent's name lower-cased with spaces as hyphens,
e.g. "Backend Developer" -> "backend-developer".

Each SKILL.md may start with YAML-style front matter (name, description);
the body after it is what gets added to the prompt.
"""

import re
from functools import lru_cache
from pathlib import Path

SKILLS_DIR = Path(__file__).resolve().parent / "Skills"
MAX_SKILL_CHARS = 6000  # keep prompts small for local Ollama models

_FRONT_MATTER = re.compile(r"\A---\s*\n(.*?)\n---\s*\n", re.DOTALL)


def role_slug(name):
    return re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")


def _parse(path):
    text = path.read_text(encoding="utf-8").replace("\r\n", "\n")
    meta = {}
    match = _FRONT_MATTER.match(text)
    if match:
        for line in match.group(1).splitlines():
            key, sep, value = line.partition(":")
            if sep:
                meta[key.strip()] = value.strip().strip("\"'")
        text = text[match.end():]
    body = text.strip()
    if len(body) > MAX_SKILL_CHARS:
        body = body[:MAX_SKILL_CHARS].rstrip() + "\n[...truncated]"
    return meta.get("name") or path.parent.name, meta.get("description", ""), body


def _skill_files(folder):
    if not folder.is_dir():
        return []
    return sorted(folder.glob("*/SKILL.md"))


@lru_cache(maxsize=None)
def load_skills(agent_name):
    """Return (name, description, body) tuples for an agent's skills."""
    files = _skill_files(SKILLS_DIR / "_shared") + _skill_files(
        SKILLS_DIR / role_slug(agent_name)
    )
    return tuple(_parse(path) for path in files)


def skills_prompt(agent_name):
    skills = load_skills(agent_name)
    if not skills:
        return ""
    parts = ["\n\n# Skills\nFollow these skills whenever they apply to the task."]
    for name, description, body in skills:
        header = f"\n## Skill: {name}"
        if description:
            header += f"\n_Use when: {description}_"
        parts.append(f"{header}\n{body}")
    return "\n".join(parts)
