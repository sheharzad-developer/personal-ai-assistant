"""A stand-in agent with canned behaviour, so the app works end to end before the real one exists.

Try messages like:
    "Send an email to sam@example.com about the Q3 budget"     -> asks you to approve an email
    "Schedule a meeting with ali@example.com about the launch" -> asks you to approve an event
    "Remember that I prefer morning meetings"                  -> saves a memory
Nothing is really sent or created.
"""

import re
from datetime import datetime, time, timedelta
from zoneinfo import ZoneInfo

from app.agent.interface import (
    ActionDecision,
    ActionResult,
    AgentReply,
    AgentRequest,
    PlanStep,
    ProposedAction,
)

EMAIL_ADDRESS = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")
CALENDAR_WORDS = ("meeting", "schedule", "calendar", "event", "call")


class MockAgent:
    def run(self, request: AgentRequest) -> AgentReply:
        text = request.message.strip()
        lowered = text.lower()
        if lowered.startswith("remember"):
            return self._remember(request, text)
        if "email" in lowered:
            return self._draft_email(request, text)
        if any(word in lowered for word in CALENDAR_WORDS):
            return self._propose_event(request, text)
        return self._introduce(request)

    def resume(self, decision: ActionDecision) -> ActionResult:
        if not decision.approved:
            return ActionResult(status="declined", message="Okay, I won't do that.")
        if decision.action_type == "send_email":
            recipients = ", ".join(decision.details.get("to", []))
            return ActionResult(
                status="success",
                message=f"Email sent to {recipients}. (Mock agent: nothing was actually sent.)",
                data={"simulated": True},
            )
        if decision.action_type == "create_calendar_event":
            title = decision.details.get("title", "Event")
            return ActionResult(
                status="success",
                message=f"Added “{title}” to your calendar. (Mock agent: nothing was actually created.)",
                data={"simulated": True},
            )
        return ActionResult(status="failed", message=f"I don't know how to do “{decision.action_type}” yet.")

    def _remember(self, request: AgentRequest, text: str) -> AgentReply:
        fact = re.sub(r"^remember(\s+that)?[\s:,]*", "", text, flags=re.IGNORECASE).strip()
        if not fact:
            return AgentReply(message="What would you like me to remember?", status="completed")
        if not request.user.memory_enabled:
            return AgentReply(message="Memory is turned off in Settings, so I won't save that.", status="completed")
        return AgentReply(
            message=f"Got it, I'll remember: {fact}",
            status="completed",
            plan=[PlanStep(description="Save to memory", status="done", tool="memory")],
            new_memories=[fact],
        )

    def _draft_email(self, request: AgentRequest, text: str) -> AgentReply:
        recipients = EMAIL_ADDRESS.findall(text) or ["sam@example.com"]
        to = ", ".join(recipients)
        topic = _topic(text)
        subject = _capitalize(topic) if topic else "Quick note"
        body = (
            f"Hi,\n\nI wanted to follow up about {topic or 'our conversation'}. "
            f"Let me know your thoughts.\n\nBest regards,\n{request.user.full_name}"
        )
        return AgentReply(
            message=f"I've drafted an email to {to}. Please review it: I'll only send it if you approve.",
            status="pending_approval",
            plan=[
                PlanStep(description="Understand the request", status="done"),
                PlanStep(description="Draft the email", status="done", tool="gmail"),
                PlanStep(description=f"Send the email to {to}", status="waiting", tool="gmail"),
            ],
            pending_approval=ProposedAction(
                action_type="send_email",
                description=f"Send email to {to}: {subject}",
                details={"to": recipients, "cc": [], "subject": subject, "body": body},
            ),
        )

    def _propose_event(self, request: AgentRequest, text: str) -> AgentReply:
        zone = ZoneInfo(request.user.timezone)
        start = datetime.combine(datetime.now(zone).date() + timedelta(days=1), time(10, 0), tzinfo=zone)
        end = start + timedelta(minutes=30)
        topic = _topic(text)
        title = _capitalize(topic) if topic else "Meeting"
        when = start.strftime("%A %d %B, %H:%M")
        return AgentReply(
            message=f"You look free tomorrow at 10:00. Shall I add “{title}” to your calendar?",
            status="pending_approval",
            plan=[
                PlanStep(description="Check your calendar for a free slot", status="done", tool="calendar"),
                PlanStep(description=f"Create the event for {when}", status="waiting", tool="calendar"),
            ],
            pending_approval=ProposedAction(
                action_type="create_calendar_event",
                description=f"Create calendar event “{title}”, {when}",
                details={
                    "title": title,
                    "start": start.isoformat(),
                    "end": end.isoformat(),
                    "attendees": EMAIL_ADDRESS.findall(text),
                    "location": None,
                    "description": None,
                },
            ),
        )

    def _introduce(self, request: AgentRequest) -> AgentReply:
        remembered = f" I'm remembering {len(request.memories)} thing(s) you told me." if request.memories else ""
        return AgentReply(
            message=(
                "I'm the stand-in (mock) agent until the real AI agent is connected. "
                "I can draft emails, schedule meetings and remember things. Try: "
                "“Send an email to sam@example.com about the Q3 budget”." + remembered
            ),
            status="completed",
            plan=[PlanStep(description="Understand the request", status="done")],
        )


def _topic(text: str) -> str | None:
    """'... about the Q3 budget.' -> 'the Q3 budget'"""
    match = re.search(r"\babout\s+(.+)", text, flags=re.IGNORECASE)
    return match.group(1).strip().rstrip(".!?") if match else None


def _capitalize(text: str) -> str:
    return text[:1].upper() + text[1:]
