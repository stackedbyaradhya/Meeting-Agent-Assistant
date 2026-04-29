from __future__ import annotations

import json
from typing import Any

try:
    from crewai import Agent, Crew, Process, Task
except ImportError:  # pragma: no cover - optional runtime dependency
    Agent = Crew = Process = Task = None  # type: ignore[assignment]

from app.core.config import settings
from app.services.llm_service import llm_service


class MeetingCrew:
    async def _run_crewai_json(
        self,
        *,
        agent_role: str,
        goal: str,
        backstory: str,
        task_description: str,
        expected_output: str,
        fallback: dict[str, Any],
    ) -> dict[str, Any]:
        if not Agent or not Task or not Crew or not settings.openrouter_api_key:
            return fallback

        try:
            agent = Agent(
                role=agent_role,
                goal=goal,
                backstory=backstory,
                verbose=False,
                memory=True,
            )
            task = Task(
                description=task_description,
                expected_output=expected_output,
                agent=agent,
            )
            crew = Crew(
                agents=[agent],
                tasks=[task],
                process=Process.sequential,
                memory=True,
                verbose=False,
            )
            result = crew.kickoff()
            raw = str(result)
            return json.loads(raw) if raw.strip().startswith("{") else fallback
        except Exception:
            return fallback

    async def scheduler(self, request_text: str, participants: list[str], timezone: str) -> dict:
        fallback = {
            "parsed_request": request_text,
            "participants": participants,
            "timezone": timezone,
            "notes": "Default scheduling used due to unavailable LLM response.",
        }
        crew_result = await self._run_crewai_json(
            agent_role="Scheduler Agent",
            goal="Plan conflict-free meetings with optimal participant availability",
            backstory="Expert EA who optimizes calendars for distributed teams and priorities.",
            task_description=(
                "Parse meeting request and return JSON with keys parsed_request, participants, timezone, notes. "
                f"request={request_text}, participants={participants}, timezone={timezone}"
            ),
            expected_output="A valid JSON object.",
            fallback=fallback,
        )
        if crew_result != fallback:
            return crew_result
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
        crew_result = await self._run_crewai_json(
            agent_role="Agenda Agent",
            goal="Create concise agendas aligned to meeting outcomes",
            backstory="Meeting strategist experienced in product, engineering, and leadership sessions.",
            task_description=(
                "Return JSON with agenda_items list. Each item must include topic, owner, duration_minutes. "
                f"topic={topic}"
            ),
            expected_output="A valid JSON object containing agenda_items.",
            fallback=fallback,
        )
        if crew_result != fallback:
            return crew_result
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
        crew_result = await self._run_crewai_json(
            agent_role="Summary Agent",
            goal="Distill meetings into outcomes, decisions, blockers, and action items",
            backstory="Chief of staff skilled in converting discussions into concise executive outputs.",
            task_description=(
                "Return JSON with summary, decisions, blockers, actions[]. "
                f"transcript={transcript}"
            ),
            expected_output="A valid JSON object with summary fields.",
            fallback=fallback,
        )
        if crew_result != fallback:
            return crew_result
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
        crew_result = await self._run_crewai_json(
            agent_role="Follow-up Agent",
            goal="Draft crisp, action-oriented follow-up communications",
            backstory="Senior operations manager writing clear follow-ups for cross-functional teams.",
            task_description=(
                "Return JSON with subject and body for meeting follow-up message. "
                f"summary={summary}, actions={actions}"
            ),
            expected_output="A valid JSON object with subject and body.",
            fallback=fallback,
        )
        if crew_result != fallback:
            return crew_result
        prompt = f"Create a professional follow-up email JSON with subject and body. summary={summary} actions={actions}"
        return await llm_service.complete_json(prompt, fallback)

    async def insights(self, stats: dict) -> dict:
        fallback = {"efficiency_score": 72, "risk": "medium", "insight": "Balanced meeting load with improvement room."}
        crew_result = await self._run_crewai_json(
            agent_role="Insights Agent",
            goal="Assess meeting productivity risk and execution quality trends",
            backstory="Data-driven people operations analyst focused on meeting ROI.",
            task_description=f"Return JSON with efficiency_score, risk, insight for stats={stats}",
            expected_output="A valid JSON object with productivity insights.",
            fallback=fallback,
        )
        if crew_result != fallback:
            return crew_result
        prompt = f"Generate productivity insights JSON for meeting stats: {stats}"
        return await llm_service.complete_json(prompt, fallback)


meeting_crew = MeetingCrew()
