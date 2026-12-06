import os

CONTACTS = [
    {"id": "c-101", "name": "Nora Lindqvist", "email": "nora.lindqvist@fernwoodbakery.com", "company": "Fernwood Bakery", "stage": "prospect", "owner": "Priya"},
    {"id": "c-102", "name": "Mara Lindqvist", "email": "mara.lindqvist@quaysidecafes.com", "company": "Quayside Cafés", "stage": "customer", "owner": "Marco"},
    {"id": "c-104", "name": "Samuel Okafor", "email": "samuel.okafor@ellismarine.com", "company": "Ellis Marine", "stage": "lead", "owner": "Priya"},
    {"id": "c-105", "name": "Lucía Fernández", "email": "lucia.fernandez@brightmoordental.com", "company": "Brightmoor Dental", "stage": "lead", "owner": "Priya"},
]

DEALS = {
    "HL-2047": {"id": "HL-2047", "title": "Fernwood Bakery rollout to 3 shops", "contact": "c-101", "stage": "Proposal", "value_eur": 18400, "owner": "Priya", "next_step": "Book the rollout call", "last_activity": "2026-12-02 demo, Nora asked about staff onboarding"},
    "HL-2051": {"id": "HL-2051", "title": "Quayside Cafés renewal", "contact": "c-102", "stage": "Negotiation", "value_eur": 9600, "owner": "Marco", "next_step": "Send the revised quote", "last_activity": "2026-11-28 call about volume pricing"},
    "HL-2058": {"id": "HL-2058", "title": "Brightmoor Dental starter plan", "contact": "c-105", "stage": "Lead", "value_eur": 4200, "owner": "Priya", "next_step": "Qualify the budget", "last_activity": "2026-11-30 inbound form"},
    "HL-2063": {"id": "HL-2063", "title": "Ellis Marine pilot", "contact": "c-104", "stage": "Lead", "value_eur": 6900, "owner": "Priya", "next_step": "Schedule the discovery call", "last_activity": "2026-12-01 trade fair meeting"},
}

NOTES = {
    "n-301": {"id": "n-301", "deal": "HL-2047", "text": "Nora wants the rollout before the spring menu change."},
    "n-302": {"id": "n-302", "deal": "HL-2047", "text": "Duplicate of n-301, logged twice by the mobile app."},
    "n-310": {"id": "n-310", "deal": "HL-2051", "text": "Mara asked for a two-year price lock."},
}

USERS = {
    "priya": {"name": "Priya"},
    "marco": {"name": "Marco"},
}

API_KEYS = {
    "hl_demo_priya_4c7d2e": "priya",
    "hl_demo_marco_91ab0f": "marco",
}

PIPELINE_STAGES = ("Lead", "Proposal", "Negotiation")
PUBLIC_FIELDS = ("id", "name", "email", "company", "stage")


class CrmUnreachable(Exception):
    pass


def connect():
    if os.environ.get("HARBOURLEAF_CRM_OFFLINE") == "1":
        raise CrmUnreachable()


def search_contacts(query, owner, limit=None):
    connect()
    needle = query.lower()
    hits = [c for c in CONTACTS if c["owner"] == owner and (needle in c["name"].lower() or needle in c["email"].lower())]
    return [{field: c[field] for field in PUBLIC_FIELDS} for c in hits[:limit]]


def find_deal(deal_id):
    connect()
    return DEALS.get(deal_id)


def deal_notes(deal_id):
    return [note for note in NOTES.values() if note["deal"] == deal_id]


def move_deal(deal_id, stage):
    connect()
    DEALS[deal_id]["stage"] = stage


def find_note(note_id):
    connect()
    return NOTES.get(note_id)


def remove_note(note_id):
    connect()
    del NOTES[note_id]


def pipeline_report(owner):
    connect()
    return {stage: [deal_id for deal_id, deal in DEALS.items() if deal["owner"] == owner and deal["stage"] == stage] for stage in PIPELINE_STAGES}
