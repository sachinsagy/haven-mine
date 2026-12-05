import asyncio
from pathlib import Path

import pytest

from mcp_server.server import check_plan, mcp

REPO = Path(__file__).resolve().parent.parent


def test_check_plan_tool_returns_missing_addresses(monkeypatch):
    monkeypatch.setenv("HAVEN_PLAN_ROOT", str(REPO))

    tools = {tool.name: tool for tool in asyncio.run(mcp.list_tools())}
    assert set(tools) == {"check_plan"}
    assert "plan_path" in tools["check_plan"].inputSchema["properties"]

    result = check_plan("fixtures/plan.json")
    assert result["passed"] is False
    assert result["missing_tag"] == [
        "aws_lambda_function.mls_feed_sync",
        "aws_s3_bucket.listing_media",
        "aws_s3_bucket.scratch",
    ]
    assert result["required_tag"] == "landlord_account_id"
    assert result["idempotency_key"].startswith("sha256:")


def test_check_plan_tool_refuses_paths_outside_allowed_root(tmp_path, monkeypatch):
    monkeypatch.setenv("HAVEN_PLAN_ROOT", str(tmp_path))
    with pytest.raises(ValueError):
        check_plan(str(REPO / "fixtures" / "plan.json"))
    with pytest.raises(ValueError):
        check_plan("../plan.json")
