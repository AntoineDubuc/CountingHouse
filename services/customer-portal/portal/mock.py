"""Placeholder content for portal screens that have no backend yet.

Team members and plan feature lists are not stored in billing-api. These
helpers fill those screens so the portal reads like the finished product;
buttons that would change them are marked ``data-mock`` in the templates and
only show a "coming soon" notice.
"""
import hashlib

PLAN_FEATURES = {
    "starter": ["Online booking & reminders", "Patient records", "Email support"],
    "team": ["Everything in Starter", "Shared calendars & rooms", "Insurance claims", "Priority email & chat"],
    "plus": ["Everything in Team", "Multi-location reporting", "Custom forms & intake", "Dedicated success manager"],
}

FIRST = ["Maya", "Daniel", "Priya", "Jordan", "Elena", "Marcus", "Hannah", "Theo", "Aisha", "Lucas",
         "Grace", "Owen", "Sofia", "Ethan", "Nora", "Samuel", "Leah", "Isaac", "Chloe", "Ravi"]
LAST = ["Chen", "Okafor", "Patel", "Nguyen", "Garcia", "Brooks", "Kim", "Silva", "Novak", "Reyes",
        "Hughes", "Ali", "Moreau", "Larsen", "Ito", "Fischer", "Costa", "Walsh", "Haddad", "Singh"]
ROLES = ["Practice manager", "Front desk", "Clinician", "Billing", "Clinician", "Assistant"]
LAST_ACTIVE = ["Today", "Today", "Yesterday", "2 days ago", "This week", "Last week"]


def plan_family(code: str) -> str:
    return code.split("-", 1)[0]


def plan_features(code: str) -> list[str]:
    return PLAN_FEATURES.get(plan_family(code), [])


def team_members(customer: dict, seats: int) -> list[dict]:
    """A stable, made-up team for this customer, one member per used seat."""
    domain = customer.get("email", "@example.com").split("@")[-1]
    seed = int(hashlib.sha256(str(customer.get("id")).encode()).hexdigest(), 16)
    members = []
    for i in range(max(seats, 1)):
        first = FIRST[(seed + i * 7) % len(FIRST)]
        last = LAST[(seed // 3 + i * 11) % len(LAST)]
        members.append(
            {
                "name": f"{first} {last}",
                "email": f"{first.lower()}.{last.lower()}@{domain}",
                "role": "Owner" if i == 0 else ROLES[(seed + i) % len(ROLES)],
                "last_active": LAST_ACTIVE[(seed + i) % len(LAST_ACTIVE)],
            }
        )
    return members
