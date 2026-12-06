import os

CONTACTS = [
    {"id": "c-101", "name": "Nora Lindqvist", "email": "nora.lindqvist@fernwoodbakery.com", "company": "Fernwood Bakery", "stage": "prospect", "owner": "Priya"},
    {"id": "c-102", "name": "Mara Lindqvist", "email": "mara.lindqvist@quaysidecafes.com", "company": "Quayside Cafés", "stage": "customer", "owner": "Marco"},
    {"id": "c-104", "name": "Samuel Okafor", "email": "samuel.okafor@ellismarine.com", "company": "Ellis Marine", "stage": "lead", "owner": "Priya"},
    {"id": "c-105", "name": "Lucía Fernández", "email": "lucia.fernandez@brightmoordental.com", "company": "Brightmoor Dental", "stage": "lead", "owner": "Priya"},
]

PUBLIC_FIELDS = ("id", "name", "email", "company", "stage")


class CrmUnreachable(Exception):
    pass


def connect():
    if os.environ.get("HARBOURLEAF_CRM_OFFLINE") == "1":
        raise CrmUnreachable()


def search_contacts(query, limit=None):
    connect()
    needle = query.lower()
    hits = [c for c in CONTACTS if needle in c["name"].lower() or needle in c["email"].lower()]
    return [{field: c[field] for field in PUBLIC_FIELDS} for c in hits[:limit]]
