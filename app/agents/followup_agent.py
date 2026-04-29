from app.crew.meeting_crew import meeting_crew


async def run_followup_agent(summary: str, actions: list[dict]) -> dict:
    return await meeting_crew.followup(summary, actions)
