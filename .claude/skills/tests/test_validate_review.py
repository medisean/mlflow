import argparse
import json
from pathlib import Path
from typing import Any

import pytest
from skills.commands.validate_review import DEFAULT_SCHEMA, format_path, run

BODY = "Overall the change looks good.\n\n🤖 Generated with Claude"
CRITICAL = {"path": "a.py", "body": "🔴 **CRITICAL:** unhandled None", "line": 1, "side": "RIGHT"}


def write_payload(tmp_path: Path, payload: dict[str, Any]) -> argparse.Namespace:
    path = tmp_path / "review-payload.json"
    path.write_text(json.dumps(payload))
    return argparse.Namespace(payload=path, schema=DEFAULT_SCHEMA)


def test_run_reports_the_event_and_comment_count(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    run(write_payload(tmp_path, {"event": "COMMENT", "body": BODY, "comments": [CRITICAL]}))
    assert capsys.readouterr().out.strip() == "OK: event=COMMENT, comments=1"


def test_run_exits_nonzero_and_reports_each_error(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    args = write_payload(tmp_path, {"event": "APPROVE", "body": BODY, "comments": [CRITICAL]})
    with pytest.raises(SystemExit, match="1") as exc:
        run(args)

    assert exc.value.code == 1
    err = capsys.readouterr().err
    assert "failed schema validation" in err
    assert "event" in err


@pytest.mark.parametrize(
    ("path", "expected"),
    [
        ([], "<root>"),
        (["event"], "event"),
        (["comments", 0, "body"], "comments[0].body"),
        ([0], "[0]"),
    ],
)
def test_format_path(path: list[str | int], expected: str) -> None:
    assert format_path(path) == expected
