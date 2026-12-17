"""An extractive, two-tap development respondent. One immutable evidence line per reply."""

from .model import letter

QUESTIONS = (
    "Which exact dates or duration describe an exceptional event or unreliable readings?",
    "What concrete effect, limit or second dated exception should I account for?",
)
BUDGET = len(QUESTIONS)
PROMPT = """Speak for one witness. Pick the best short line for each of the supplied questions
verbatim by its letter. Prefer precise dates for when and a stated magnitude or closure for
effect. If no magnitude, a second dated event is useful. Ignore mutually inconsistent or
irrelevant lines. Do not select the same line twice. Use an empty string if unsure.
Return {"when":"A","effect":"B"} with just the chosen letters or empty strings."""


class Respondent:
    def __init__(self, person, evidence, client, at):
        if not evidence:
            raise ValueError("No development evidence")
        self.person, self.at = person, at
        self.audit = []
        self._lines = {
            letter(i): s
            for i, s in enumerate(evidence)
            if 0 < len(s.text) <= 300 and "\n" not in s.text
        }
        self._client = client
        self._choices = None

    def answer(self, person, question, options, at):
        """Like people.answer, with a short-line response (empty options) or None."""
        if len(self.audit) >= BUDGET:
            raise ValueError("Question budget exhausted")
        text = question.get("text")
        if (
            person != self.person
            or at != self.at
            or options
            or question.get("kind") != "context"
            or question.get("place") != person
            or text not in QUESTIONS
        ):
            raise ValueError("Use the designated witness, cutoff and short-line question")
        if self._choices is None:
            self._choices = self._client.choose(
                "wording",
                PROMPT,
                {"questions": QUESTIONS, "lines": {k: v.text for k, v in self._lines.items()}},
            )
        key = self._choices.get(("when", "effect")[QUESTIONS.index(text)])
        source = self._lines.get(key) if isinstance(key, str) else None
        answer = None
        if source and not any(a["source"] == source.id for a in self.audit):
            answer = {"option": None, "via": "quote", "source": source.id, "text": source.text}
        self.audit.append(
            {
                "question": text,
                "person": person,
                "at": at,
                "cost_taps": 1,
                "source": answer["source"] if answer else None,
                "response": answer["text"] if answer else "unsure",
            }
        )
        return answer
