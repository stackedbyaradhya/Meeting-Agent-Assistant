from app.crew.meeting_crew import meeting_crew


async def run_summary_agent(transcript: str) -> dict:
    return await meeting_crew.summary(transcript)
