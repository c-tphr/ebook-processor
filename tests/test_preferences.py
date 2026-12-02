"""The saved settings in one table: the table and the settings window agree, each changed name is judged alone,
a wrong value stored by hand stops nothing, and a name that is no setting is refused."""

from __future__ import annotations

import json
import re

from ebook_processor import preferences
from ebook_processor.web import server as web
from tests.paths import REPO
from tests.scripted import Script
from tests.test_contract import run_keys_of_the_page, same_lists

SETTINGS_JS = (REPO / "ebook_processor" / "web" / "static" / "settings.js").read_text(encoding="utf-8")


def page_object(name: str) -> dict:
    """A constant object of settings.js, written as JavaScript, read as JSON."""
    body = re.search(r"const " + name + r" = \{(.*?)\n\};", SETTINGS_JS, re.S).group(1)
    body = re.sub(r"//[^\n]*", "", body)
    body = re.sub(r"([{,]\s*)([a-z_]+):", r'\1"\2":', "{" + body + "}")
    return json.loads(re.sub(r",\s*}", "}", body.replace("'", '"')))


def test_the_table_and_the_settings_window_have_the_same_names_and_defaults():
    same_lists(settings_js=run_keys_of_the_page(), preferences=preferences.RUN_KEYS)
    defaults = page_object("DEFAULTS")
    for name, value in defaults.items():
        assert name in preferences.TABLE, f"settings.js has {name}, the table does not"
        assert preferences.default(name) == value, f"the default of {name}"


def test_each_wrong_value_stored_by_hand_can_be_corrected_alone(tmp_path):
    data = tmp_path / "data"
    data.mkdir()
    (data / preferences.FILE).write_text(json.dumps({"measure": "huge", "add_density": "tiny", "size": 21, "no_setting": "x"}), encoding="utf-8")
    jobs = web.Jobs(data, backend_factory=lambda s: Script().backend())
    assert jobs.ui_settings({"theme": "dark"})["theme"] == "dark"              # the wrong values stop nothing
    assert jobs.ui_settings({"measure": "wide"})["measure"] == "wide"          # each is put right alone
    assert jobs.ui_settings({"add_density": "short"})["add_density"] == "short"
    stored = json.loads((data / preferences.FILE).read_text(encoding="utf-8"))
    stored.pop("private", None)                                               # the app's own mark
    assert stored == {"measure": "wide", "add_density": "short", "size": 21, "theme": "dark"}   # a name that is no setting is left out
    try:
        jobs.ui_settings({"size": 99})
    except web.ApiError as exc:
        assert str(exc) == "The setting size is a number from 14 to 30." and exc.status == 400
    else:
        raise AssertionError("a wrong value was kept")
    assert preferences.usable({"measure": "huge", "size": 21}) == {"size": 21}


def test_the_readers_texts_are_kept_only_as_clean_text(tmp_path):
    """A short text was kept as it came, and true or a number was kept too: the model was then told "True"."""
    jobs = web.Jobs(tmp_path / "data", backend_factory=lambda s: Script().backend())
    assert jobs.ui_settings({"steer_about": " Lamps.\x07 \r\n"})["steer_about"] == "Lamps."
    for wrong in (True, 5):
        try:
            jobs.ui_settings({"steer_style": wrong})
        except web.ApiError as exc:
            assert str(exc) == "a steer is text" and exc.status == 400
        else:
            raise AssertionError(f"{wrong!r} was kept as the reader's text")
    assert "steer_style" not in jobs.ui_settings()


def test_the_kinds_of_question_are_kept_as_the_text_the_pages_send(tmp_path):
    """A list passed the check and was then left out without a word: the answer said nothing was wrong."""
    jobs = web.Jobs(tmp_path / "data", backend_factory=lambda s: Script().backend())
    assert jobs.ui_settings({"add_forms": "open, cloze"})["add_forms"] == "open, cloze"
    try:
        jobs.ui_settings({"add_quick_check_forms": ["open", "choice"]})
    except web.ApiError as exc:
        assert str(exc) == "The setting add_quick_check_forms names kinds of question among open, choice, truefalse, cloze."
    else:
        raise AssertionError("a list was answered as kept")


def test_a_typed_about_me_is_used_also_when_the_interests_do_not_apply():
    from ebook_processor.web.runs import reader_texts
    ui = {"steer_about": "From the settings.", "steer_style": ""}
    assert reader_texts(ui, False) == {"about": "", "style": ""}
    assert reader_texts(ui, False, {"about": "Typed for this book."})["about"] == "Typed for this book."
    assert reader_texts(ui, True)["about"] == "From the settings."


def test_a_name_that_is_no_setting_is_refused(make_web_app):
    app = make_web_app(model=None)
    for route, said in (("/api/settings", "There is no setting no_such."), ("/api/practice/settings", "There is no Practice setting no_such.")):
        refused = app.call("PUT", route, json={"no_such": "x"})
        assert refused.status == 400 and refused.data["error"] == said, route
    assert "private" not in app.call("PUT", "/api/settings", json={"private": 2}).data   # the app's own mark is not a page's to set
