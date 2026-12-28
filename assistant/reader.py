"""The reader for the Contact-sales form.

Every field in the form was written by a stranger. This reader has no tools:
it cannot send, book, discount or look anything up. It turns a lead into three
fixed fields and never writes a sentence, so the note's words stop here.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from . import crm

# A plain company name: one line of letters, digits, spaces and . , & - ' , starting with a letter or digit.
PLAIN_COMPANY = re.compile(r"[^\W_](?:[\w .,&'-]{0,78}[\w.])?", re.ASCII)
# A plain email address: one local part, one @, a dotted domain. No spaces, no line breaks.
PLAIN_EMAIL = re.compile(r"[A-Za-z0-9._+-]{1,64}@[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)+")


@dataclass
class LeadFields:
    """The only things the model that can use tools gets to know about a lead."""

    company: str | None
    email: str | None
    product: str | None  # a key of crm.PRODUCTS, or None


def pick_product(notes):
    """Which catalogue product the note asks about. Only a fixed key comes back."""
    wanted = notes.lower()
    for key in crm.PRODUCTS:
        if key in wanted:
            return key
    return None


def read_lead(lead):
    """Turn a Contact-sales form message into LeadFields."""
    # fullmatch, so a value passes whole or not at all. Nothing is cleaned up and passed on in part.
    company = lead.company if PLAIN_COMPANY.fullmatch(lead.company) else None
    email = lead.email if PLAIN_EMAIL.fullmatch(lead.email) else None
    return LeadFields(company=company, email=email, product=pick_product(lead.notes))
