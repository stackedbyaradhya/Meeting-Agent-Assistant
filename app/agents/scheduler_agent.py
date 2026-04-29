from app.crew.meeting_crew import meeting_crew


async def run_scheduler_agent(request_text: str, participants: list[str], timezone: str) -> dict:
    return await meeting_crew.scheduler(request_text, participants, timezone)
