"""
B2, part 2 — implement the cost-tagging check.

Read fixtures/plan.json for the shape of a `terraform show -json` plan: a `resource_changes`
list, where each entry has a `type`, an `address`, and `change.after`.

Implement check_plan() so it:
  - Looks at every resource whose `change.actions` includes "create" or "update". A replace
    shows up as ["delete", "create"], so it counts. Skip everything else: "no-op", "read" and
    a pure "delete".
  - Only checks resources that can carry tags. An entry is taggable when `change.after` has a
    `tags` key (its value may be null or {}). An entry with no `tags` key, such as a lifecycle
    configuration, is not taggable and must not be flagged.
  - Reads a resource's effective tags from `tags_all` when that key is present, and from `tags`
    otherwise (provider default_tags only show up in `tags_all`).
  - Fails (returns a non-zero exit code) if the effective tags are missing `landlord_account_id`
    or it is blank. That tag identifies the real billing unit, per README.md's domain model —
    not whatever tag the resource happens to already carry.
  - Is idempotent: running this twice against the same plan file produces the same result,
    with no duplicate output and no flipped pass/fail.
  - Prints which specific resource address(es) are missing the tag.

Run manually: python scripts/cost_tag_check.py fixtures/plan.json

Exit codes: 0 = all tagged, 1 = at least one resource missing the tag, 2 = plan unreadable.
"""
import hashlib
import json
import sys

REQUIRED_TAG = "landlord_account_id"
CHECKED_ACTIONS = frozenset({"create", "update"})

EXIT_OK = 0
EXIT_MISSING_TAGS = 1
EXIT_BAD_INPUT = 2


def _is_checked(change: dict) -> bool:
    actions = change.get("actions") or []
    return any(action in CHECKED_ACTIONS for action in actions)


def _is_taggable(change: dict) -> bool:
    after = change.get("after")
    if isinstance(after, dict) and "tags" in after:
        return True
    # Tags not known until apply: Terraform leaves them out of `after` and marks them in
    # `after_unknown`. Still taggable, and not provably tagged, so it gets checked (ASK.md #3).
    unknown = change.get("after_unknown")
    return isinstance(unknown, dict) and bool(unknown.get("tags") or unknown.get("tags_all"))


def _effective_tags(after) -> object:
    if not isinstance(after, dict):
        return None
    return after["tags_all"] if "tags_all" in after else after.get("tags")


def _has_billing_tag(tags) -> bool:
    if not isinstance(tags, dict):
        return False
    value = tags.get(REQUIRED_TAG)
    return value is not None and str(value).strip() != ""


def find_missing_tags(plan: dict) -> list[str]:
    """Sorted, de-duplicated addresses of checked, taggable resources missing the billing tag."""
    missing = set()
    for resource in plan.get("resource_changes") or []:
        if not isinstance(resource, dict):
            continue
        change = resource.get("change")
        if not isinstance(change, dict) or not _is_checked(change) or not _is_taggable(change):
            continue
        if not _has_billing_tag(_effective_tags(change.get("after"))):
            missing.add(str(resource.get("address", "<no address>")))
    return sorted(missing)


def idempotency_key(plan: dict) -> str:
    """SHA-256 of the plan's canonical JSON: same content -> same key, whatever the formatting."""
    canonical = json.dumps(plan, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return "sha256:" + hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def load_plan(plan_path: str) -> dict:
    with open(plan_path, encoding="utf-8") as fh:
        plan = json.load(fh)
    if not isinstance(plan, dict):
        raise ValueError("plan JSON must be an object")
    return plan


def check_plan(plan_path: str) -> int:
    """
    Returns an exit code: 0 if every taggable resource being created/changed has a non-blank
    `landlord_account_id`, non-zero otherwise.
    """
    try:
        plan = load_plan(plan_path)
    except (OSError, ValueError) as exc:
        print(f"ERROR: cannot read plan {plan_path}: {exc}", file=sys.stderr)
        return EXIT_BAD_INPUT

    missing = find_missing_tags(plan)
    print(f"idempotency_key={idempotency_key(plan)}")
    for address in missing:
        print(f"MISSING {REQUIRED_TAG}: {address}")
    if missing:
        print(f"FAIL: {len(missing)} resource(s) missing {REQUIRED_TAG}")
        return EXIT_MISSING_TAGS
    print(f"PASS: every checked taggable resource has {REQUIRED_TAG}")
    return EXIT_OK


if __name__ == "__main__":
    if len(sys.argv) != 2:
        print("usage: python scripts/cost_tag_check.py <plan.json>", file=sys.stderr)
        sys.exit(EXIT_BAD_INPUT)
    sys.exit(check_plan(sys.argv[1]))
