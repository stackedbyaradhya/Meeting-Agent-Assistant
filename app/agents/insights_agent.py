from app.crew.meeting_crew import meeting_crew


async def run_insights_agent(stats: dict) -> dict:
    return await meeting_crew.insights(stats)
