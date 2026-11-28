import asyncio

import httpx

from moodle_mcp import server

WRITES = {"moodle_submit_assignment", "moodle_call", "moodle_download"}


def _tools():
    return asyncio.run(server.mcp.list_tools())


def test_all_tools_registered():
    names = {t.name for t in _tools()}
    assert len(names) == 17  # bump this when you add a tool
    assert {"moodle_deadlines", "moodle_read", "moodle_functions"} <= names


def test_only_the_writing_tools_are_marked_writable():
    writable = {t.name for t in _tools() if not (t.annotations and t.annotations.readOnlyHint)}
    assert writable == WRITES


def test_every_tool_has_a_description():
    assert all((t.description or "").strip() for t in _tools())


def test_guard_redacts_tokens_from_http_errors():
    def boom():
        raise httpx.ConnectError("failed for url 'https://moodle.example.edu/webservice/pluginfile.php/1/a.pdf?token=abc123'")

    out = server._guard(boom)
    assert out["errorcode"] == "httperror"
    assert "abc123" not in out["error"]


def test_download_tool_is_confined_to_the_downloads_folder(monkeypatch, tmp_path):
    class Fake:
        def download(self, fileurl, dest, within=None):
            return f"{dest}|{within}"

    monkeypatch.setattr(server, "_client", Fake())
    out = server.moodle_download("https://moodle.example.edu/pluginfile.php/1/a.pdf", "~/Desktop")
    assert out == {"path": f"~/Desktop|{server.DOWNLOAD_DIR}"}
