"""What the tool makes of the messages of Claude Code and Codex: a limit of the plan, a failure that may pass, a
tool that is not ready, or an error. The messages here are written by hand from what the tools are known to say.
When a real message is met, add it to the table with what it must give (``docs/implementation`` section 6)."""

from __future__ import annotations

import pytest

from ebook_processor.llm import (
    BackendError,
    BackendUnavailable,
    ClaudeCodeBackend,
    CodexBackend,
    Completion,
    UsageLimitError,
    _transient,
    _with_retries,
    extract_json,
)

LIMIT, TRANSIENT, UNAVAILABLE, ERROR = "the plan's limit", "temporary", "not ready", "error"


def kind(exc: BackendError) -> str:
    if isinstance(exc, UsageLimitError):
        return LIMIT
    if isinstance(exc, BackendUnavailable):
        return UNAVAILABLE
    return TRANSIENT if getattr(exc, "transient", False) else ERROR


CLAUDE = [  # (message, the status Claude Code reports, what it must give)
    ("Rate limit reached for requests", 429, TRANSIENT),
    ("API Error: 429 rate_limit_error", None, TRANSIENT),
    ("You've hit your limit · resets 5pm (Europe/Budapest)", 429, LIMIT),
    ("Claude AI usage limit reached|1764432000", None, LIMIT),
    ("You've hit your usage limit. At this rate it resets at 5pm.", None, LIMIT),        # "rate" is not a rate limit
    ("Claude usage limit reached; upgrade for a higher rate", 429, LIMIT),
    ("You're out of extra usage", None, LIMIT),
    ("error_max_structured_output_retries", None, TRANSIENT),
    ("API Error: 529 Overloaded", 529, TRANSIENT),
    ("Request timed out", None, TRANSIENT),
    ("Invalid API key · Please run /login", None, UNAVAILABLE),
    ("error: unknown option '--json-schema'", None, UNAVAILABLE),
    ("Prompt is too long", None, ERROR),
]

CODEX = [
    ("stream error: exceeded retry limit, last status: 429 Too Many Requests", TRANSIENT),
    ("You've hit your usage limit. Upgrade to Plus to continue.", LIMIT),
    ("stream disconnected before completion", TRANSIENT),
    ("Not logged in. Run codex login", UNAVAILABLE),
    ("unexpected status 400 Bad Request: invalid schema", ERROR),
]


@pytest.mark.parametrize("message, status, wanted", CLAUDE)
def test_a_message_of_claude_code_is_read_rightly(message, status, wanted):
    assert kind(ClaudeCodeBackend._classify(message, status)) == wanted


@pytest.mark.parametrize("message, wanted", CODEX)
def test_a_message_of_codex_is_read_rightly(message, wanted):
    assert kind(CodexBackend._classify(message)) == wanted


def test_an_old_claude_code_is_named_with_its_version():
    said = str(ClaudeCodeBackend._classify("error: unknown option '--json-schema'", None, "1.0.3 (Claude Code)"))
    assert said.startswith("Claude Code 1.0.3 (Claude Code) is too old for this tool. Update it (`claude update`")


def test_a_reply_that_did_not_fit_its_schema_is_tried_once_more_only():
    tries = []

    def once() -> Completion:
        tries.append(1)
        raise ClaudeCodeBackend._classify("error_max_structured_output_retries", None)
    with pytest.raises(BackendError, match="after 2 attempts"):
        _with_retries("Claude", "check", 3, (0.0,), lambda s: None, once)
    assert len(tries) == 2                                                  # the first and one more, not four
    tries.clear()

    def other() -> Completion:
        tries.append(1)
        raise _transient("Request timed out")
    with pytest.raises(BackendError):
        _with_retries("Claude", "check", 3, (0.0,), lambda s: None, other)
    assert len(tries) == 4                                                  # other failures keep their three


@pytest.mark.parametrize("reply, wanted", [
    ('{"a": 1}', {"a": 1}),
    ('Here it is:\n```json\n{"a": 1}\n```', {"a": 1}),
    ('Here it is: {"a": 1}. I hope {this} helps.', {"a": 1}),           # prose after it holds a brace
    ('A set {x} first, then {"a": {"b": 2}} and more text }', {"a": {"b": 2}}),
    ("No JSON at all.", None),
])
def test_the_json_in_a_reply_is_found_also_with_prose_around_it(reply, wanted):
    assert extract_json(reply) == wanted
