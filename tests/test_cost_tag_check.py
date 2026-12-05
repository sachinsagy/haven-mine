"""
Write tests here proving:
  1. Happy path: running the check against fixtures/plan.json flags the resources that are
     missing `landlord_account_id` and passes the rest. Work out the right result for every
     entry in the fixture from the rules in scripts/cost_tag_check.py.
  2. Idempotency: running the check twice against the same plan file produces the same
     result both times, with no duplicated output.

Use a test double / your own in-memory plan dict where you don't need a real file on disk —
you don't need to shell out to the real script for every case.
"""
import copy
import json
import random
from pathlib import Path

import pytest

from scripts.cost_tag_check import check_plan, find_missing_tags, idempotency_key

FIXTURE = Path(__file__).resolve().parent.parent / "fixtures" / "plan.json"

# Worked out entry by entry from the docstring rules (see DESIGN_NOTES.md).
EXPECTED_MISSING = [
    "aws_lambda_function.mls_feed_sync",   # tags: {}
    "aws_s3_bucket.listing_media",         # only tenant_id, the wrong key
    "aws_s3_bucket.scratch",               # tags: null
]
EXPECTED_NOT_FLAGGED = [
    "aws_s3_bucket.landlord_media[0]",                               # has la-001
    "aws_lambda_function.screening_report_export",                   # update, has la-002
    "aws_s3_bucket_lifecycle_configuration.listing_media_archive",   # no tags key: not taggable
    "aws_lambda_function.report_worker",                             # replace, has la-002
    "aws_s3_bucket.audit_logs",                                      # tags_all wins over tags
    "aws_lambda_function.legacy_exporter",                           # pure delete
    "aws_lambda_function.notifier",                                  # no-op
]


@pytest.fixture
def plan():
    return json.loads(FIXTURE.read_text(encoding="utf-8"))


def _rc(address, actions, after, after_unknown=None):
    change = {"actions": actions, "after": after}
    if after_unknown is not None:
        change["after_unknown"] = after_unknown
    return {"address": address, "type": address.split(".")[0], "change": change}


def _plan(*resource_changes):
    return {"format_version": "1.2", "resource_changes": list(resource_changes)}


def _write(tmp_path, plan_dict, name="plan.json", **dump_kwargs):
    path = tmp_path / name
    path.write_text(json.dumps(plan_dict, **dump_kwargs), encoding="utf-8")
    return path


# --- 1. Happy path against the real fixture --------------------------------------------

def test_fixture_flags_exactly_the_untagged_resources(plan):
    assert find_missing_tags(plan) == EXPECTED_MISSING


def test_check_plan_on_fixture_fails_and_prints_each_address(capsys):
    assert check_plan(str(FIXTURE)) != 0
    out = capsys.readouterr().out
    for address in EXPECTED_MISSING:
        assert f"MISSING landlord_account_id: {address}\n" in out
    for address in EXPECTED_NOT_FLAGGED:
        assert address not in out


# --- Rules from the docstring, one in-memory case each (test doubles, no files) --------

LA = {"landlord_account_id": "la-001"}


@pytest.mark.parametrize(
    "resource, flagged",
    [
        (_rc("r.create_ok", ["create"], {"tags": LA}), False),
        (_rc("r.update_wrong_key", ["update"], {"tags": {"tenant_id": "ten-1"}}), True),
        (_rc("r.replace_missing", ["delete", "create"], {"tags": {}}), True),
        (_rc("r.create_before_destroy", ["create", "delete"], {"tags": {}}), True),
        (_rc("r.pure_delete", ["delete"], None), False),
        (_rc("r.noop", ["no-op"], {"tags": {}}), False),
        (_rc("r.read", ["read"], {"tags": {}}), False),
        (_rc("r.not_taggable", ["create"], {"rule": []}), False),
        (_rc("r.tags_null", ["create"], {"tags": None}), True),
        (_rc("r.blank", ["create"], {"tags": {"landlord_account_id": ""}}), True),
        (_rc("r.whitespace", ["create"], {"tags": {"landlord_account_id": "   "}}), True),
        (_rc("r.wrong_case", ["create"], {"tags": {"Landlord_Account_Id": "la-001"}}), True),
        (_rc("r.default_tags", ["create"], {"tags": {}, "tags_all": LA}), False),
        (_rc("r.tags_all_wins", ["create"], {"tags": LA, "tags_all": {"x": "y"}}), True),
        (_rc("r.tags_all_null", ["create"], {"tags": LA, "tags_all": None}), True),
        # Tags unknown until apply: Terraform omits them from `after` (ASK.md #3: fail).
        (_rc("r.unknown_tags", ["create"], {}, after_unknown={"tags": True}), True),
    ],
    ids=lambda v: v["address"] if isinstance(v, dict) else str(v),
)
def test_rules(resource, flagged):
    assert (find_missing_tags(_plan(resource)) == [resource["address"]]) is flagged


# --- Generic parsing: edit a copy of the fixture and re-run ----------------------------

def test_edited_copy_of_fixture_changes_result_accordingly(plan, tmp_path, capsys):
    edited = copy.deepcopy(plan)
    by_address = {rc["address"]: rc for rc in edited["resource_changes"]}
    # Fix one, delete one, add a resource type that isn't in the original fixture at all.
    by_address["aws_s3_bucket.listing_media"]["change"]["after"]["tags"] = {
        "landlord_account_id": "la-001"
    }
    edited["resource_changes"].remove(by_address["aws_s3_bucket.scratch"])
    edited["resource_changes"].append(
        _rc("aws_sqs_queue.events", ["create"], {"name": "events", "tags": {"team": "x"}})
    )

    path = _write(tmp_path, edited, indent=2)
    assert check_plan(str(path)) != 0
    out = capsys.readouterr().out
    assert "MISSING landlord_account_id: aws_sqs_queue.events" in out
    assert "MISSING landlord_account_id: aws_lambda_function.mls_feed_sync" in out
    assert "aws_s3_bucket.listing_media" not in out
    assert "aws_s3_bucket.scratch" not in out


def test_all_tagged_plan_passes(tmp_path):
    path = _write(tmp_path, _plan(_rc("aws_sns_topic.t", ["create"], {"tags": LA})))
    assert check_plan(str(path)) == 0


# --- 2. Idempotency --------------------------------------------------------------------

def test_running_twice_gives_identical_result_and_output(capsys):
    first_code = check_plan(str(FIXTURE))
    first_out = capsys.readouterr().out
    second_code = check_plan(str(FIXTURE))
    second_out = capsys.readouterr().out

    assert first_code == second_code != 0
    assert first_out == second_out
    lines = [line for line in first_out.splitlines() if line.startswith("MISSING")]
    assert len(lines) == len(set(lines)) == len(EXPECTED_MISSING)


def test_check_does_not_modify_the_plan_file(tmp_path, plan):
    path = _write(tmp_path, plan)
    before = path.read_bytes()
    check_plan(str(path))
    check_plan(str(path))
    assert path.read_bytes() == before


def test_duplicate_entries_for_same_address_reported_once():
    entry = _rc("aws_s3_bucket.dup", ["create"], {"tags": {}})
    assert find_missing_tags(_plan(entry, copy.deepcopy(entry))) == ["aws_s3_bucket.dup"]


def test_result_does_not_depend_on_resource_order(plan):
    shuffled = copy.deepcopy(plan)
    random.Random(42).shuffle(shuffled["resource_changes"])
    assert find_missing_tags(shuffled) == find_missing_tags(plan)


def test_idempotency_key_ignores_formatting_but_tracks_content(plan, tmp_path):
    compact = _write(tmp_path, plan, name="a.json")
    pretty = _write(tmp_path, plan, name="b.json", indent=4)
    key_compact = idempotency_key(json.loads(compact.read_text(encoding="utf-8")))
    key_pretty = idempotency_key(json.loads(pretty.read_text(encoding="utf-8")))
    assert key_compact == key_pretty

    changed = copy.deepcopy(plan)
    changed["resource_changes"][0]["change"]["after"]["tags"] = {}
    assert idempotency_key(changed) != key_compact


# --- Bad input fails closed with a distinct exit code ----------------------------------

def test_missing_file_is_an_error(tmp_path):
    assert check_plan(str(tmp_path / "nope.json")) == 2


def test_invalid_json_is_an_error(tmp_path):
    path = tmp_path / "bad.json"
    path.write_text("{not json", encoding="utf-8")
    assert check_plan(str(path)) == 2


def test_non_object_plan_is_an_error(tmp_path):
    path = _write(tmp_path, [1, 2, 3])
    assert check_plan(str(path)) == 2
