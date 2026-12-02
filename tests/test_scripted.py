"""The stand-in for the model answers as the real tools can: each reply fits the schema of its own call, also when a
run makes calls side by side."""

from __future__ import annotations

import threading

from tests.scripted import Script


def test_calls_side_by_side_each_get_a_reply_to_their_own_schema():
    script, held, answered = Script(), threading.Event(), {}
    plain = {"type": "object", "required": ["question", "answer"], "properties": {"question": {}, "answer": {}}}

    class Slow(dict):
        """A schema whose first look waits until the other call has been answered."""
        def get(self, *args):
            held.wait(10)
            return super().get(*args)

    with_forms = Slow(required=["question", "answer", "form"], properties={**plain["properties"], "form": {"enum": ["choice"]}})
    prompt = "A question on a highlight.\nHIGHLIGHT (chapter 2)\nThe lamp is lit at sunset and put out at sunrise.\n"
    first = threading.Thread(target=lambda: answered.update(forms=script.reply("draft", "", prompt, with_forms)))
    first.start()
    answered["plain"] = script.reply("draft", "", prompt, plain)
    held.set()
    first.join(10)
    assert "form" in answered["forms"] and "form" not in answered["plain"]
