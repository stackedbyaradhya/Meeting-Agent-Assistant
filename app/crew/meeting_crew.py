from __future__ import annotations

from app.services.llm_service import llm_service


class MeetingCrew:
    async def scheduler(self, request_text: str, participants: list[str], timezone: str) -> dict:
        fallback = {
            "parsed_request": request_text,
            "participants": participants,
            "timezone": timezone,
            "notes": "Default scheduling used due to unavailable LLM response.",
        }
        prompt = (
            "Parse this meeting request and produce scheduling JSON with parsed_request, "
            f"participants, timezone, and notes.\nrequest={request_text}\nparticipants={participants}\ntimezone={timezone}"
        )
        return await llm_service.complete_json(prompt, fallback)

    async def agenda(self, topic: str) -> dict:
        fallback = {
            "agenda_items": [
                {"topic": "Context and goal alignment", "owner": "Organizer", "duration_minutes": 10},
                {"topic": "Discussion and blockers", "owner": "Team", "duration_minutes": 15},
                {"topic": "Decisions and action recap", "owner": "Manager", "duration_minutes": 5},
            ]
        }
        prompt = (
            "Generate a concise agenda JSON under key agenda_items for topic. "
            "Each item must have topic, owner, duration_minutes.\n"
            f"topic={topic}"
        )
        return await llm_service.complete_json(prompt, fallback)

    async def summary(self, transcript: str) -> dict:
        fallback = {
            "summary": transcript[:400],
            "decisions": "No explicit decisions detected.",
            "blockers": "No explicit blockers detected.",
            "actions": [],
        }
        prompt = (
            "Summarize this transcript into JSON fields summary, decisions, blockers, actions[]. "
            f"transcript={transcript}"
        )
        return await llm_service.complete_json(prompt, fallback)

    async def followup(self, summary: str, actions: list[dict]) -> dict:
        fallback = {
            "subject": "Meeting follow-up",
            "body": f"Summary:\n{summary}\n\nActions:\n{actions}",
        }
        prompt = f"Create a professional follow-up email JSON with subject and body. summary={summary} actions={actions}"
        return await llm_service.complete_json(prompt, fallback)

    async def insights(self, stats: dict) -> dict:
        fallback = {"efficiency_score": 72, "risk": "medium", "insight": "Balanced meeting load with improvement room."}
        prompt = f"Generate productivity insights JSON for meeting stats: {stats}"
        return await llm_service.complete_json(prompt, fallback)


meeting_crew = MeetingCrew()
