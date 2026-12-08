# Acceptance criteria — MVP

- Open local home page and see all six catalog services.
- Market Research × 1 + Business Strategy × 1 + Business Consultation × 2 = 100,000 RUB before discount.
- Expected discount: 0%; final total: 100,000 RUB.
- Create a proposal for `Vector Group`; it appears in the list. Restart the server: the saved proposal and PDF remain available.
- PDF opens and contains client, selected services, quantities, subtotal, discount and final total, matching the saved proposal.
- Reject empty items, unknown service, duplicate service, zero/negative/non-integer quantity, blank client; client-submitted prices never determine totals.
- Missing PDF ID returns 404. Saved proposals are not changed by later pricing logic.
- `python -m pytest -q` passes; README describes launch and tests.

