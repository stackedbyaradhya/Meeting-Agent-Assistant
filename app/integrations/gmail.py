def send_email(to: str, subject: str, body: str) -> dict:
    return {"provider": "gmail", "to": to, "subject": subject, "status": "stubbed"}
