# ASK.md

Fill this in before you write any B2 code.

List up to five questions you would ask the product owner about B2 (the access check and the
cost-tagging check). Next to each one, write the assumption you'll build on until you get an
answer.

> Note: the assignment brief calls this task **B1** (and the MCP wrapper B2); the repo templates
> call it B2/B3. Same work: `app/access_control.py` and `scripts/cost_tag_check.py`.

| # | Question | Assumption I'll make |
|---|---|---|
| 1 | Can the tenancy data be inconsistent: duplicate tenant/property IDs, or a blank `landlord_account_id` on a manager or property? | Treat any ambiguity as "can't decide" and deny. More than one record with the same ID → deny. A blank landlord account on either side never counts as a match (two blanks are not "the same account"). |
| 2 | Resources that serve every landlord (shared/platform infrastructure) have no single billing owner. Should they be exempt, carry a special value, or fail? | No exemptions. They fail and are listed by address, so a human decides how to bill them. I won't invent a "shared" tag value the billing system may not understand. |
| 3 | If tags are only known after apply (Terraform shows them as unknown in the plan), should the check pass or fail? | Fail. If the plan can't show a non-blank `landlord_account_id`, the resource isn't proven billable. |
| 4 | What counts as a valid `landlord_account_id` value: any non-blank string, or must it match a real account / a format like `la-NNN`? Is the key case-sensitive? | Any non-blank value passes (whitespace-only counts as blank). The key is matched exactly (AWS tag keys are case-sensitive). I won't validate against a list of accounts, because the plan doesn't contain one. |
| 5 | Is "idempotent" only about this script's output, or will results be posted somewhere (PR comment, ticket) that must not be duplicated? | The check is a pure function of the plan file's contents: same bytes → same exit code and the same sorted, de-duplicated list of addresses. The idempotency key is a hash of the plan content, so a downstream reporter can skip a plan it has already reported. Details are in DESIGN_NOTES.md. |
