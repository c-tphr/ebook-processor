"""The whole command line of each model tool, written out by hand.

The options belong to Claude Code and to Codex, not to this tool. A rename of the tool's own words must never change
one of them, so each list here is a literal one and is not built from the code's names.
"""

from __future__ import annotations

import json
from pathlib import Path

from ebook_processor.llm import ClaudeCodeBackend, CodexBackend

SCHEMA = {"type": "object", "properties": {"ranges": {"type": "array"}}}
SYSTEM = Path("held") / "instructions.md"
PICTURES = Path("work") / "pictures"


def test_claude_code_is_asked_with_these_options():
    backend = ClaudeCodeBackend(executable="claude-stand-in", effort="high")
    assert backend.command(SYSTEM, SCHEMA, "opus", None) == [
        "claude-stand-in", "-p",
        "--output-format", "json",
        "--json-schema", json.dumps(SCHEMA, separators=(",", ":")),
        "--system-prompt-file", str(SYSTEM),
        "--no-session-persistence",
        "--strict-mcp-config",
        "--disable-slash-commands",
        "--setting-sources", "",
        "--permission-prompts", "none",
        "--tools", "",
        "--model", "opus",
        "--effort", "high",
    ]


def test_claude_code_in_figures_mode_may_read_the_pictures_only():
    backend = ClaudeCodeBackend(executable="claude-stand-in")
    assert backend.command(SYSTEM, SCHEMA, None, PICTURES) == [
        "claude-stand-in", "-p",
        "--output-format", "json",
        "--json-schema", json.dumps(SCHEMA, separators=(",", ":")),
        "--system-prompt-file", str(SYSTEM),
        "--no-session-persistence",
        "--strict-mcp-config",
        "--disable-slash-commands",
        "--setting-sources", "",
        "--permission-prompts", "none",
        "--tools", "Read",
        "--allowedTools", f"Read({PICTURES.as_posix()}/**)",
        "--add-dir", str(PICTURES),
    ]


def test_codex_is_asked_with_these_options():
    backend = CodexBackend(executable="codex-stand-in", effort="high")
    schema, answer = Path("held") / "schema.json", Path("held") / "answer.txt"
    assert backend.command(SYSTEM, schema, answer, "gpt-6.1-sol", None) == [
        "codex-stand-in", "exec", "--json", "--color", "never",
        "--ephemeral",
        "--skip-git-repo-check",
        "--ignore-user-config",
        "--ignore-rules",
        "--sandbox", "read-only",
        "--output-schema", str(schema),
        "--output-last-message", str(answer),
        "-c", f"model_instructions_file={SYSTEM}",
        "-c", "project_doc_max_bytes=0",
        "-c", "include_apps_instructions=false",
        "-c", "include_collaboration_mode_instructions=false",
        "-c", "include_environment_context=false",
        "-c", "include_permissions_instructions=false",
        "--model", "gpt-6.1-sol",
        "-c", "model_reasoning_effort=high",
        "-",
    ]


def test_codex_in_figures_mode_works_in_the_pictures_folder_and_says_so():
    backend = CodexBackend(executable="codex-stand-in")
    schema, answer = Path("held") / "schema.json", Path("held") / "answer.txt"
    assert backend.command(SYSTEM, schema, answer, None, PICTURES) == [
        "codex-stand-in", "exec", "--json", "--color", "never",
        "--ephemeral",
        "--skip-git-repo-check",
        "--ignore-user-config",
        "--ignore-rules",
        "--sandbox", "read-only",
        "--output-schema", str(schema),
        "--output-last-message", str(answer),
        "-c", f"model_instructions_file={SYSTEM}",
        "-c", "project_doc_max_bytes=0",
        "-c", "include_apps_instructions=false",
        "-c", "include_collaboration_mode_instructions=false",
        "-",
    ]
