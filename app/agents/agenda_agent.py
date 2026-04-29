from app.crew.meeting_crew import meeting_crew


async def run_agenda_agent(topic: str) -> dict:
    return await meeting_crew.agenda(topic)
