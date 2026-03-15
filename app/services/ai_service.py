"""AI module: Claude API for email analysis, with heuristic fallback."""

import json
import logging
import re
from datetime import datetime, timedelta

from app.config import settings
from app.schemas.task import TaskHints

logger = logging.getLogger(__name__)

# --- Heuristic fallback ---

_URGENT_KEYWORDS = [
    "срочно", "urgent", "asap", "немедленно", "критично", "critical",
]
_HIGH_KEYWORDS = [
    "важно", "important", "приоритет", "priority", "deadline",
]
_DATE_PATTERNS = [
    (r"(\d{1,2})[./](\d{1,2})[./](\d{4})", "%d.%m.%Y"),
    (r"(\d{1,2})[./](\d{1,2})[./](\d{2})", "%d.%m.%y"),
]
_DEADLINE_MARKERS = [
    "до", "until", "deadline", "срок", "к дате", "не позднее", "by",
]


def _heuristic_extract(subject: str, body: str) -> TaskHints:
    text = f"{subject} {body}".lower()

    priority = "medium"
    confidence = 0.3
    for kw in _URGENT_KEYWORDS:
        if kw in text:
            priority = "urgent"
            confidence = 0.7
            break
    if priority == "medium":
        for kw in _HIGH_KEYWORDS:
            if kw in text:
                priority = "high"
                confidence = 0.5
                break

    deadline = None
    for marker in _DEADLINE_MARKERS:
        idx = text.find(marker)
        if idx == -1:
            continue
        after = text[idx: idx + 50]
        for pattern, fmt in _DATE_PATTERNS:
            m = re.search(pattern, after)
            if m:
                try:
                    deadline = datetime.strptime(m.group(0), fmt)
                    confidence = max(confidence, 0.6)
                except ValueError:
                    pass
                break
        if deadline:
            break

    title = subject or "Task from email"
    title = re.sub(r"^(re|fwd|fw|отв|пересл):\s*", "", title, flags=re.IGNORECASE).strip()

    return TaskHints(
        suggested_title=title,
        suggested_priority=priority,
        suggested_deadline=deadline,
        confidence=confidence,
    )


# --- Claude API ---

def _claude_extract(subject: str, body: str) -> TaskHints | None:
    """Use Claude API to analyze email and extract task hints."""
    try:
        import anthropic

        client = anthropic.Anthropic(api_key=settings.ANTHROPIC_API_KEY)

        prompt = f"""Analyze this email and extract task information.

Subject: {subject}
Body (first 2000 chars): {body[:2000]}

Respond with JSON only, no explanation:
{{
  "title": "concise task title",
  "priority": "low|medium|high|urgent",
  "deadline": "YYYY-MM-DD or null",
  "confidence": 0.0-1.0
}}"""

        message = client.messages.create(
            model="claude-haiku-4-5-20251001",
            max_tokens=200,
            messages=[{"role": "user", "content": prompt}],
        )

        text = message.content[0].text.strip()
        # Extract JSON from response
        json_match = re.search(r"\{[^}]+\}", text, re.DOTALL)
        if not json_match:
            return None

        data = json.loads(json_match.group())

        deadline = None
        if data.get("deadline") and data["deadline"] != "null":
            try:
                deadline = datetime.fromisoformat(data["deadline"])
            except ValueError:
                pass

        return TaskHints(
            suggested_title=data.get("title", subject or "Task from email"),
            suggested_priority=data.get("priority", "medium"),
            suggested_deadline=deadline,
            confidence=float(data.get("confidence", 0.8)),
        )
    except Exception as e:
        logger.warning("Claude API failed, falling back to heuristics: %s", e)
        return None


# --- Public API ---

def extract_task_hints(subject: str, body: str) -> TaskHints:
    """Extract task hints from email. Uses Claude API if enabled, else heuristics."""
    if settings.AI_ENABLED and settings.ANTHROPIC_API_KEY:
        result = _claude_extract(subject, body)
        if result:
            return result

    return _heuristic_extract(subject, body)


def categorize_email(subject: str, body: str, sender: str) -> dict:
    """Categorize an email using AI. Returns category and suggested actions."""
    if not (settings.AI_ENABLED and settings.ANTHROPIC_API_KEY):
        return {"category": "general", "actions": [], "summary": ""}

    try:
        import anthropic

        client = anthropic.Anthropic(api_key=settings.ANTHROPIC_API_KEY)

        prompt = f"""Categorize this email and suggest actions.

From: {sender}
Subject: {subject}
Body (first 1500 chars): {body[:1500]}

Respond with JSON only:
{{
  "category": "invoice|report|meeting|task|newsletter|personal|support|general",
  "actions": ["suggested action 1", "suggested action 2"],
  "summary": "one-line summary of the email"
}}"""

        message = client.messages.create(
            model="claude-haiku-4-5-20251001",
            max_tokens=200,
            messages=[{"role": "user", "content": prompt}],
        )

        text = message.content[0].text.strip()
        json_match = re.search(r"\{[^}]+\}", text, re.DOTALL)
        if json_match:
            return json.loads(json_match.group())
    except Exception as e:
        logger.warning("Claude categorize failed: %s", e)

    return {"category": "general", "actions": [], "summary": ""}
