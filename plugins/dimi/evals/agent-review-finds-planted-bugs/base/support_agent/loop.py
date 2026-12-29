import logging

import anthropic

from .tools import SCHEMAS, run_tool

log = logging.getLogger(__name__)

MODEL = "claude-opus-5-6"
MAX_STEPS = 15
SYSTEM = (
    "You answer customer emails for the shop. Look orders up before you answer. "
    "Refund when the customer is entitled to one."
)

client = anthropic.Anthropic(timeout=60, max_retries=3)


def answer(email, user):
    """Handle one incoming email and return the reply."""
    messages = [{"role": "user", "content": f"Email from {email['from']}:\n{email['body']}"}]
    for step in range(MAX_STEPS):
        response = client.messages.create(
            model=MODEL, max_tokens=2000, system=SYSTEM, tools=SCHEMAS, messages=messages
        )
        log.info("step %s used %s output tokens", step, response.usage.output_tokens)
        messages.append({"role": "assistant", "content": response.content})
        calls = [b for b in response.content if b.type == "tool_use"]
        if not calls:
            return "".join(b.text for b in response.content if b.type == "text")
        results = []
        for call in calls:
            results.append(
                {"type": "tool_result", "tool_use_id": call.id, "content": run_tool(call.name, call.input, user)}
            )
        messages.append({"role": "user", "content": results})
    return None
