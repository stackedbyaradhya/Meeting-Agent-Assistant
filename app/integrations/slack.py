def send_slack_message(channel: str, message: str) -> dict:
    return {"provider": "slack", "channel": channel, "status": "stubbed"}
