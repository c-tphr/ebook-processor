"""The saved settings in one table (E15): the table and the settings window agree, each changed name is judged alone,
a wrong value stored by hand stops nothing, and an unknown name is kept."""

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


def test_the_table_and_the_settings_window_have_the_same_names_defaults_and_choices():
    same_lists(settings_js=run_keys_of_the_page(), preferences=preferences.RUN_KEYS)
    defaults = page_object("DEFAULTS")
    for name, value in defaults.items():
        assert name in preferences.TABLE, f"settings.js has {name}, the table does not"
        assert preferences.default(name) == value, f"the default of {name}"
    choices = re.search(r"const ONE_OF = \{(.*?)\n\};", SETTINGS_JS, re.S).group(1)
    for name, listed in re.findall(r"([a-z_]+): \[([^\]]*)\]", choices):
        page = [v.strip().strip('"') for v in listed.split(",")]
        assert tuple(page) == preferences.TABLE[name][1][1], f"the choices of {name}"


def test_each_wrong_value_stored_by_hand_can_be_corrected_alone(tmp_path):
    data = tmp_path / "data"
    data.mkdir()
    (data / preferences.FILE).write_text(json.dumps({"measure": "huge", "add_density": "tiny", "size": 21, "later_name": "kept"}), encoding="utf-8")
    jobs = web.Jobs(data, backend_factory=lambda s: Script().backend())
    assert jobs.ui_settings({"theme": "dark"})["theme"] == "dark"              # the wrong values stop nothing
    assert jobs.ui_settings({"measure": "wide"})["measure"] == "wide"          # each is put right alone
    assert jobs.ui_settings({"add_density": "short"})["add_density"] == "short"
    stored = json.loads((data / preferences.FILE).read_text(encoding="utf-8"))
    stored.pop("private", None)                                               # the app's own mark (C12)
    assert stored == {"measure": "wide", "add_density": "short", "size": 21, "later_name": "kept", "theme": "dark"}
    try:
        jobs.ui_settings({"size": 99})
    except web.ApiError as exc:
        assert str(exc) == "The setting size is a number from 14 to 30." and exc.status == 400
    else:
        raise AssertionError("a wrong value was kept")
    assert preferences.usable({"measure": "huge", "size": 21}) == {"size": 21}


def test_a_typed_about_me_is_used_also_when_the_interests_do_not_apply():
    from ebook_processor.web.runs import Runs
    ui = {"steer_about": "From the settings.", "steer_style": ""}
    assert Runs._own_texts(ui, False) == {"about": "", "style": ""}
    assert Runs._own_texts(ui, False, {"about": "Typed for this book."})["about"] == "Typed for this book."
    assert Runs._own_texts(ui, True)["about"] == "From the settings."


def test_names_this_version_does_not_know_are_kept_within_limits(make_web_app):
    """S19, J14: a name no table knows was stored as it came, so a page or a script could fill the file."""
    app = make_web_app(model=None)
    for route in ("/api/settings", "/api/practice/settings"):
        assert app.call("PUT", route, json={"from_a_newer_page": "kept"}).status == 200
        refused = app.call("PUT", route, json={"too_long": "x" * 300})
        assert refused.status == 400 and "at most 200 characters" in refused.data["error"], route
        for n in range(60):
            reply = app.call("PUT", route, json={f"newer_{n}": n})
            if reply.status != 200:
                break
        assert reply.status == 400 and "50 settings this version does not know" in reply.data["error"], route
