#!/usr/bin/env python3
"""Screen a local MCP stdio capture without printing its contents or pathname.

This is a conservative framing and envelope check, not an MCP session test.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

VERSION = "2.0"
MAX_LINE_BYTES = 8 * 1024 * 1024
MAX_CAPTURE_BYTES = 64 * 1024 * 1024


class PrivateArgumentParser(argparse.ArgumentParser):
    def error(self, message: str) -> None:
        # argparse's original message can contain arguments supplied by callers.
        self.exit(2, "ERROR: invalid arguments; use --help\n")


def parse_args() -> argparse.Namespace:
    parser = PrivateArgumentParser(
        prog="mcp-stdout-validator.py",
        description="Locally screen newline-delimited MCP JSON-RPC messages.",
    )
    parser.add_argument("--version", action="version", version=VERSION)
    parser.add_argument("stdout_log", help="Path to a completed local capture")
    return parser.parse_args()


def is_message_id(value: Any) -> bool:
    # JSON true/false are not integer message identifiers.
    return isinstance(value, str) or type(value) is int


def reject_constant(value: str) -> None:
    # NaN and Infinity are accepted by Python's default decoder, but not JSON.
    raise ValueError("non-standard JSON constant")


def unique_object(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate object key")
        result[key] = value
    return result


def envelope_problem(value: Any) -> str | None:
    if not isinstance(value, dict) or value.get("jsonrpc") != "2.0":
        return "expected a JSON-RPC 2.0 object"

    if sum(field in value for field in ("method", "result", "error")) != 1:
        return "expected exactly one method, result, or error field"

    if "method" in value:
        if not isinstance(value["method"], str):
            return "method must be a string"
        if "params" in value and not isinstance(value["params"], dict):
            return "MCP params must be an object"
        if "id" in value and not is_message_id(value["id"]):
            return "request id must be a string or integer"
        return None

    if "result" in value:
        if not is_message_id(value.get("id")):
            return "result response requires a string or integer id"
        if not isinstance(value["result"], dict):
            return "MCP result must be an object"
        return None

    # Error responses may lack a readable request ID. Accept absent or null IDs
    # here for compatibility with uncorrelatable legacy JSON-RPC errors.
    if value.get("id") is not None and not is_message_id(value["id"]):
        return "invalid error response id"
    error = value["error"]
    if (
        not isinstance(error, dict)
        or type(error.get("code")) is not int
        or not isinstance(error.get("message"), str)
    ):
        return "error response requires integer code and string message"
    return None


def fail(reason: str, line_number: int | None = None, code: int = 1) -> int:
    location = f"line {line_number}: " if line_number is not None else ""
    # Callers pass only constant reason strings, never input or exception text.
    print(f"FAILED: {location}{reason}", file=sys.stderr)
    return code


def main() -> int:
    args = parse_args()
    checked = 0
    total_bytes = 0
    try:
        path = Path(args.stdout_log).expanduser()
        if not path.is_file():
            return fail("capture is not a readable regular file", code=2)
        with path.open("rb") as capture:
            while True:
                raw = capture.readline(MAX_LINE_BYTES + 1)
                if not raw:
                    break
                line_number = checked + 1
                total_bytes += len(raw)
                if len(raw) > MAX_LINE_BYTES:
                    return fail("line exceeds local screening limit", line_number)
                if total_bytes > MAX_CAPTURE_BYTES:
                    return fail("capture exceeds local screening limit", line_number)
                if not raw.endswith(b"\n"):
                    return fail("missing final newline delimiter", line_number)
                if not raw.strip():
                    return fail("blank line is not a protocol message", line_number)
                try:
                    message = json.loads(
                        raw.decode("utf-8"),
                        parse_constant=reject_constant,
                        object_pairs_hook=unique_object,
                    )
                except UnicodeDecodeError:
                    return fail("invalid UTF-8", line_number)
                except (ValueError, RecursionError):
                    return fail("invalid or unsupported JSON", line_number)

                problem = envelope_problem(message)
                if problem:
                    return fail(problem, line_number)
                checked += 1
    except (OSError, RuntimeError, ValueError, MemoryError):
        return fail("capture could not be safely processed", code=2)
    except KeyboardInterrupt:
        return fail("validation interrupted", code=2)

    if checked == 0:
        return fail("empty capture; no protocol evidence")

    print(f"PASS: {checked} message(s) passed basic framing and envelope checks.")
    print("Lifecycle, response correlation, method schemas and authorization are not verified.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
