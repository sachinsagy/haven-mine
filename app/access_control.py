"""
B2, part 1 — implement can_access_screening_report().

Read README.md's domain model first. A ScreeningReport belongs to a Tenant, a Tenant belongs to
a Property, and a Property belongs to a LandlordAccount. A PropertyManager is scoped to exactly
one LandlordAccount.

Work out from that hierarchy which boundary actually gates access to a ScreeningReport.

Answer: the LandlordAccount. Ownership is resolved by walking
report -> tenant -> property -> landlord_account_id. No shortcut ID is trusted, and any
missing, duplicated or blank link denies access (fail closed).
"""
from app.models import PropertyManager, ScreeningReport, Property, Tenant


def _single(items, item_id):
    """Return the only item with this id, or None if there are zero or several."""
    matches = [i for i in items if i.id == item_id]
    return matches[0] if len(matches) == 1 else None


def can_access_screening_report(
    actor: PropertyManager,
    report: ScreeningReport,
    *,
    properties: list[Property],
    tenants: list[Tenant],
) -> bool:
    """
    actor: the PropertyManager requesting access
    report: the ScreeningReport they're trying to view
    properties: all known Property records
    tenants: all known Tenant records

    Return True if actor may view report, False otherwise. Fail closed — if anything needed to
    make this determination is missing (tenant not found, property not found), return False.
    """
    if actor is None or report is None:
        return False

    actor_account = actor.landlord_account_id
    if not actor_account or not actor_account.strip():
        return False

    tenant = _single(tenants, report.tenant_id)
    if tenant is None:
        return False

    prop = _single(properties, tenant.property_id)
    if prop is None:
        return False

    owner_account = prop.landlord_account_id
    if not owner_account or not owner_account.strip():
        return False

    return owner_account == actor_account
