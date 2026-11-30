"""One form for a question the reader writes or rewords (E12), and a question from a highlight reworded where it is
met: at a checkpoint and in Practice, keeping its grade and its card."""

from __future__ import annotations

import json

from playwright.sync_api import Page, expect

from tests.browser.helpers import SELECT, App, Reader, highlight


def card(book: App, qid: str) -> dict | None:
    """The question's card in Practice, as stored; None before it has one (a question met at its checkpoint becomes
    a card when Practice next reads the book)."""
    path = book.folder / "srs.json"
    return json.loads(path.read_text(encoding="utf-8"))["cards"].get(qid) if path.is_file() else None


def test_a_highlights_question_reworded_at_a_checkpoint_keeps_its_grade_and_card(reader: Reader, page: Page, book: App):
    book.call("PUT", "/settings", json_body={"hq_review": "auto"})   # accepted without asking, asked at the checkpoint
    reader.open("2:0", "scroll")
    page.evaluate(SELECT, [2, 7])
    page.locator(".tip button", has_text="Question").click()
    page.wait_for_function("() => asking.pending.length === 0 && NB.questions.length > 0 && NB.questions[0].status === 'accepted'", timeout=10000)
    qid = page.evaluate("() => NB.questions[0].id")
    reader.open("2:0", "page")
    reader.read_to_checkpoint()
    reader.answer("Correct")
    reader.answer("Correct")
    box = page.locator(".cp")
    expect(box.locator(".head")).to_contain_text("from your highlight")
    box.get_by_role("button", name="Reveal answer").click()
    box.get_by_role("button", name="Incorrect", exact=False).first.click()
    graded = reader.saved()["grades"][qid]
    before = card(book, qid)
    box.get_by_role("button", name="Edit question").click()
    question = box.get_by_label("Question")
    question.fill("")
    box.get_by_role("button", name="Save").click()
    expect(box.get_by_role("alert")).to_contain_text("a question needs a question")   # refused: the form stays
    question.fill("What reached the rock, in my own words?")
    box.get_by_role("button", name="Save").click()
    expect(box.locator("h1")).to_have_text("What reached the rock, in my own words?")
    assert reader.saved()["grades"][qid] == graded
    assert card(book, qid) == before
    assert next(q for q in book.call("GET", f"/jobs/{book.id}/questions")["questions"] if q["id"] == qid)["question"] == \
        "What reached the rock, in my own words?"


def test_a_highlights_question_reworded_in_practice_keeps_its_card(reader: Reader, page: Page, book: App):
    reader.open("2:0", "scroll")
    highlight(reader, 2, 7)
    hid = book.notes()["highlights"][0]["id"]
    reader.page.evaluate("() => jump(3, 0)")
    reader.saved()
    made = book.call("POST", f"/jobs/{book.id}/questions", json_body={"highlight": hid, "question": "Asked later, in practice?", "answer": "Yes."})
    qid = next(q["id"] for q in made["questions"])
    page.goto(book.url + "/#/practice")
    expect(page.locator(".pr h1")).to_have_text("Asked later, in practice?")
    page.get_by_role("button", name="Reveal answer").click()
    page.get_by_role("button", name="Forgot").click()          # the card has an answer and an interval now
    expect(page.locator(".pr h1")).to_have_text("Asked later, in practice?")   # forgotten: it comes back today
    for _ in range(100):                                       # the answer is stored: wait for it, not for a time
        if (card(book, qid) or {}).get("reviews"):
            break
        page.wait_for_timeout(50)
    before = card(book, qid)
    assert before["reviews"]
    page.get_by_role("button", name="Reveal answer").click()
    page.get_by_role("button", name="Edit question").click()
    page.locator(".pr").get_by_label("Question").fill("Asked later, and reworded?")
    page.locator(".pr").get_by_role("button", name="Save").click()
    expect(page.locator(".pr h1")).to_have_text("Asked later, and reworded?")
    assert card(book, qid) == before


def test_a_refused_reword_in_the_readers_questions_panel_stays_with_its_sentence(reader: Reader, page: Page, book: App):
    reader.open("2:0", "scroll")
    highlight(reader, 2, 7)
    hid = book.notes()["highlights"][0]["id"]
    book.call("POST", f"/jobs/{book.id}/questions", json_body={"highlight": hid, "question": "Mine?", "answer": "Yes."})
    page.evaluate("async () => { NB = await App.api(`/jobs/${ID}/notes`); asking = await App.api(`/jobs/${ID}/questions`); NB.questions = asking.questions; }")
    page.evaluate("(h) => questionPanel(h)", hid)
    one = page.locator(".hq .one[data-q]")
    one.get_by_role("button", name="Reword").click()
    panel = page.locator(".hq")
    panel.get_by_label("Answer").fill("")
    panel.get_by_role("button", name="Save").click()
    expect(panel.get_by_role("alert")).to_contain_text("a question needs an answer")
    expect(panel.get_by_label("Question")).to_have_value("Mine?")
