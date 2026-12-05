"""
Write tests here proving:
  1. A PropertyManager scoped to la-001 (pm-001) is DENIED access to la-002's tenant's
     screening report (rep-002).
  2. The same PropertyManager (pm-001) IS allowed access to their own account's screening
     report (rep-001).

Use the `property_managers`, `properties`, `tenants`, and `screening_reports` fixtures from
conftest.py — don't re-invent the seed data here.
"""
from app.access_control import can_access_screening_report
from app.models import PropertyManager, Tenant


def _by_id(items, item_id):
    return next(i for i in items if i.id == item_id)


def _check(pm, report, properties, tenants):
    return can_access_screening_report(pm, report, properties=properties, tenants=tenants)


# --- Required by the brief -------------------------------------------------------------

def test_pm_denied_report_under_other_landlord_account(
    property_managers, screening_reports, properties, tenants
):
    pm = _by_id(property_managers, "pm-001")          # scoped to la-001
    report = _by_id(screening_reports, "rep-002")     # under la-002
    assert _check(pm, report, properties, tenants) is False


def test_pm_allowed_report_under_own_landlord_account(
    property_managers, screening_reports, properties, tenants
):
    pm = _by_id(property_managers, "pm-001")
    report = _by_id(screening_reports, "rep-001")     # under la-001
    assert _check(pm, report, properties, tenants) is True


# --- Fail-closed cases (docstring + ASK.md #1) -----------------------------------------

def test_denied_when_tenant_not_found(property_managers, screening_reports, properties):
    pm = _by_id(property_managers, "pm-001")
    report = _by_id(screening_reports, "rep-001")
    assert _check(pm, report, properties, tenants=[]) is False


def test_denied_when_property_not_found(property_managers, screening_reports, tenants):
    pm = _by_id(property_managers, "pm-001")
    report = _by_id(screening_reports, "rep-001")
    assert _check(pm, report, properties=[], tenants=tenants) is False


def test_denied_when_tenant_id_is_ambiguous(
    property_managers, screening_reports, properties, tenants
):
    """Two tenants sharing an ID, one under another landlord account: can't decide, so deny."""
    pm = _by_id(property_managers, "pm-001")
    report = _by_id(screening_reports, "rep-001")
    other_property = next(p for p in properties if p.landlord_account_id != pm.landlord_account_id)
    duplicate = Tenant(id=report.tenant_id, name="duplicate", property_id=other_property.id)
    assert _check(pm, report, properties, [*tenants, duplicate]) is False


def test_blank_landlord_account_never_matches(screening_reports, properties, tenants):
    blank_pm = PropertyManager(id="pm-blank", name="Blank", landlord_account_id="")
    for report in screening_reports:
        assert _check(blank_pm, report, properties, tenants) is False
