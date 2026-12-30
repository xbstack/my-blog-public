# MCP -32700 Parse Error: 30-Second Diagnostic Checklist

For parse errors, Tool list failed, and startup failures in a local stdio MCP server.

## Identify the failing layer

- Process startup fails: inspect stderr for paths, privileges and dependency errors before attributing the problem to JSON parsing.
- Protocol stream fails to parse: inspect stdout for ordinary logs, banners, truncated messages or invalid encoding.
- Valid JSON but failed methods: check lifecycle and method schemas for the actual negotiated MCP version (legacy initialize and modern self-describing requests are not interchangeable).

## Basic screening of a private synthetic capture

Use authorized requests containing no real data in an isolated test server. Capture the original stdout and stderr bytes separately with a trusted client into a directory accessible only to the current account. Do not upload production logs, credentials, private paths or business results. Complete the capture before validation. The paths are illustrative:

macOS / Linux:

```bash
python3 mcp-stdout-validator.py --version
python3 mcp-stdout-validator.py "/path/to/private-test/stdout.log"
```

Windows PowerShell:

```powershell
python .\mcp-stdout-validator.py --version
python .\mcp-stdout-validator.py "C:\path\to\private-test\stdout.log"
```

Preserve original bytes rather than text-converted or terminal-copy output. Validator 2.0 reads local files without network access or starting a server; no log contents, pathnames or raw exceptions are echoed. A failure prints only its line number and fixed classification. Existing private captures still require access and retention controls.

- Exit 0: a nonempty capture passes basic UTF-8, framing, JSON and MCP envelope checks; not evidence of lifecycle, authorization or business success.
- Exit 1: empty/blank-only capture, unterminated frame, failed validation or exceeded local size limits (8 MiB per line, 64 MiB total, not protocol limits).
- Exit 2: argument or file-processing failure.

Valid error responses can also pass. If an active server has an empty capture, verify that a suitable request was sent and capture again. This is neither evidence of health nor direct evidence of a server fault. Separately verify response correlation, target schema and permissions; remove private captures afterward.

2026-12-29: each 2.0 language download passed 31 local synthetic regression checks (62 total), not a production server test.

Full guide: [MCP Parse Error](https://www.xbstack.com/en/ai/mcp-json-rpc-parse-error/?utm_source=github&utm_medium=referral&utm_campaign=mcp_parse_error_fix&utm_content=diagnostic_readme).
