"""Reproduce the record measured at c1d20a4b, before the final synthetic review.

These overrides intentionally preserve the original limitations. Using a different
reader can generate an unrecorded question. New applications should import
loop.pwd5.Ledger instead. No data or score selection enters these rules.
"""

from loop.pwd5 import Ledger, Reader, amount


class StudyReader(Reader):
    spans = Reader._spans
    size_text = staticmethod(amount.range_text)


class StudyRecord(Ledger):
    reader = StudyReader

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.origins = {}
        self.quotes = {}

    def _provenance(self, origin, words):
        source = self.origins.get(origin) or self.quotes.get(words) or origin
        if origin:
            self.origins[origin] = source
        if words:
            self.quotes[words] = source
        return source, ""

    def _remember_answer(self, person, note):
        pass  # The measured record keyed the reply only by the specific question.

    def _ambiguous_reply(self, n):
        return n.reply == "no" and not (n.size_words and n.start_words and n.end_words)

    def _same_event(self, c, alt):
        return not c.point

    def _firm(self, c):
        return not c.hedged

    def _relative(self, usual, factor):
        return usual * factor

    def _supported(self, c, errors):
        return errors.mean() < 0 and (c.end <= self.cut or errors[-1] < 0)
