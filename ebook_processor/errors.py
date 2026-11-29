"""The one base class of every error that is meant for the person using the tool.

Its message is one or more sentences for them. A command prints it after "ebook-processor: " and ends with exit
status 1; the app answers the request with it (``web.common.answer_for`` says with which status and code). An
error that is not a ``UserError`` is a fault of the tool: the app answers 500 and prints where it happened.

This module imports nothing of the tool, so that every module can use it."""

from __future__ import annotations


class UserError(Exception):
    """Something went wrong that the person can act on. ``status`` is the app's answer for it when the class
    does not decide (400 when neither does); ``code`` is a short name that a page can decide on; ``extra`` holds
    more members of the app's answer, for a page that acts on them."""

    status: int | None = None
    code: str | None = None
    extra: dict | None = None

    def __init__(self, *args: object, status: int | None = None, code: str | None = None, extra: dict | None = None):
        super().__init__(*args)
        if status is not None:
            self.status = status
        if code is not None:
            self.code = code
        if extra is not None:
            self.extra = extra
