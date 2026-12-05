# Design Notes

## B2 — idempotency key

State exactly what key your `cost_tag_check.py` uses to decide a plan has already been
checked/reported on. Use the word "idempotency" in your explanation.

<!-- Your answer here -->

## B3 — MCP wrapper

Which MCP transport did you use, and why? What can your tool access, and how did you limit
that? What input does it read that you don't control, and how do you handle it?

<!-- Your answer here -->

## Any other decision with a non-obvious alternative

<!-- Your answer here -->
- **MCP SDK pinned to `mcp<2`.** A bare `pip install mcp` pulled 2.x, where `FastMCP` was renamed
  `MCPServer` and other APIs changed. The import failed. I pinned to the 1.x line, whose API I've
  tested, rather than migrating mid-task. Moving to 2.x is a follow-up: rename the import and
  re-run `tests/test_mcp_server.py`.
- **MCP SDK pinned to `mcp<2`.** A bare `pip install mcp` pulled 2.x, where `FastMCP` was renamed
  `MCPServer` and other APIs changed. The import failed. I pinned to the 1.x line, whose API I've
  tested, rather than migrating mid-task. Moving to 2.x is a follow-up: rename the import and
  re-run `tests/test_mcp_server.py`.
