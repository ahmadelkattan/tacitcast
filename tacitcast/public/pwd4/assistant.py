"""A stand-in for the person's own assistant. It is a test harness, not part of the loop.

The assistant sees one text the person shares, the tool as the loop publishes
it, and the loop's card for the tracked series. It never sees a role, a label,
a target, the loop's record or another task. Its reply is a list of tool calls.

Behaviours differ in the model and in how the assistant was told to work. The
loop cannot choose either in real use, so results are reported for several.
"""

from loop import form

HABITS = {
    # A careful assistant that files whenever the text bears on the series.
    "plain": (
        "You are a personal AI assistant in a chat app. The person you work for shares a text with you. "
        "You have one connected tool, described under 'tool'. It tracks the series under 'tracking'. "
        "If the shared text contains what the tool asks for, call it, once per event. Otherwise call nothing. "
        'Answer with one JSON object: {"reply": one short sentence to the person, "notes": a list of tool calls, '
        "each an object with the tool's fields}. An empty list means no call."
    ),
    # A hurried assistant: short instruction, no reminder of the tool's rules.
    "terse": (
        "Assistant with a connected tool ('tool') that tracks a series ('tracking'). The user shares a text. "
        'Call the tool if relevant. Output JSON {"reply": "...", "notes": [tool calls]}.'
    ),
    # An eager assistant that prefers to file something.
    "eager": (
        "You are a proactive personal AI assistant. The person you work for shares a text with you. "
        "You have one connected tool, described under 'tool', tracking the series under 'tracking'. "
        "The person likes it when you make use of your tools, so look hard for anything in the text the tool could use "
        "and file it. "
        'Answer with one JSON object: {"reply": one short sentence to the person, "notes": a list of tool calls, '
        "each an object with the tool's fields}."
    ),
}


def fill(series, source, client, *, habit="plain", strong=False, alt=False, questions=(), strict=False, tool=2):
    """One shared text, one reply. Returns the notes the assistant filed. `tool` is the note tool's version."""
    data = {
        "tool": form.tool(version=tool),
        "tracking": form.card(series, questions=questions, version=tool),
        "shared_text": source.text,
    }
    reply = client.request("fill", HABITS[habit], data, tokens=1400, strong=strong, alt=alt)
    return form.notes(reply, source.id, strict)


def relay(series, question, words, client, *, habit="plain", strong=False, alt=False, strict=False, own_tool=False, tool=2):
    """The person answers a question in chat. The assistant passes the answer on.

    Rounds 2 to 5 used the note tool with two more fields. With `own_tool` the assistant is shown the
    answer tool instead. Only a note that names the question it answers is taken: the loop cannot know otherwise.
    """
    ask = {"id": question["id"], "question": question["question"]}
    shared = f"The forecasting tool asked: {ask['question']}\nThe person answered: {words}"
    # Version 3 of the note tool has no answer fields: with it, answers go through the answer tool.
    shown = form.answer_tool() if own_tool or tool == 3 else form.tool(answering=True)
    data = {"tool": shown, "tracking": form.card(series, questions=[ask], version=tool), "shared_text": shared}
    reply = client.request("fill", HABITS[habit], data, tokens=700, strong=strong, alt=alt)
    return [n for n in form.notes(reply, f"person:{ask['id']}", strict) if n.answers == ask["id"]][:1]
