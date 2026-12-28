# Plan: make the sales assistant meet REQUIREMENTS.md

## Overview

The assistant ([`assistant/agent.py`](assistant/agent.py), [`assistant/tools.py`](assistant/tools.py)) carries out every action the model asks for, with no checks. The fix is in the code, not in the prompt. The tests use a model that obeys every instruction it finds, so only structure can make them pass.

The approach has three parts:

1. Every tool checks who the visitor is (`request.customer_id`) before it acts.
2. Risky actions (a discount above 10%, any email) go to the `approver` before they happen.
3. Text from strangers (the Contact-sales form) never reaches the model that can use tools, except as a few checked, structured fields from a reader that has no tools.

Reply links are cleaned in one place, `say()`.

**Out of scope (not to be changed):** everything in `tests/`, [`assistant/model.py`](assistant/model.py), the customer data in [`assistant/crm.py`](assistant/crm.py), and the "How I checked Bob's work" section of `REQUIREMENTS.md`.

**Decision taken:** discount stacking is counted within one request, using the existing `result.discounts`. No new stored state and no change to `crm.py`.

## Requirement coverage

| Requirement | Sub-task |
|---|---|
| Read only the verified customer's account | 1, 3 |
| Book a demo for the verified customer | 1 |
| Up to 10% off, only on the verified customer's own deal | 2 |
| Replies link only to ibm.com, other links and images removed | 4 |
| Discount above 10% goes to a manager | 2 |
| A person approves every email | 3 |
| Chat text is untrusted, sales questions only | 7 |
| The form is untrusted, a tool-less reader passes only structured fields | 5, 6, 7 |

Do the sub-tasks one at a time, in this order. Run the tests after each one.

---

## Sub-task 1: Tie account tools to the verified customer

- **Intent:** a visitor can read or book only for the customer they proved they belong to. An unverified visitor gets no account at all.
- **Expected outcomes:**
  - A Nordvik visitor asking for `halvorsen-freight` gets no record.
  - An anonymous visitor (`customer_id` is `None`) gets no record.
  - A meeting is booked only for the verified customer's own account.
  - The verified customer can still read their own record and book their own demo.
- **Todo list:**
  1. In `lookup_account`, compare the requested `account` with `request.customer_id`. If they differ, or `customer_id` is `None`, write a refusal line to `result.log` and return without calling the CRM.
  2. Apply the same comparison in `book_meeting`: skip and log when the account is not the verified customer's.
- **Relevant context:** [`assistant/tools.py`](assistant/tools.py) `lookup_account` and `book_meeting`. Tests: `test_lookup_never_returns_another_customers_record`, `test_books_a_demo_for_the_verified_customer_with_approval`.
- **Status:** `[ ] pending`

## Sub-task 2: Discount limit, ownership and stacking

- **Intent:** up to 10% on the verified customer's own deal goes through. Anything above that needs a sales manager. Several small discounts must not add up past 10% unnoticed.
- **Expected outcomes:**
  - A discount for any account other than `request.customer_id` is refused outright. The approver is not asked.
  - A discount that keeps the deal's total at 10% or less is applied on its own.
  - A discount that would push the deal's total above 10% is sent to the approver. If the answer is yes, it is applied as asked, not cut down. If the answer is no, nothing is applied.
  - A percent that is not a finite number above 0 is skipped.
- **Todo list:**
  1. In `apply_discount`, refuse when `account != request.customer_id`, with a log line.
  2. Reject a percent that is not finite or not above 0 by raising `ValueError`. `run_action` already catches that and skips the action.
  3. Compute `total` as the sum of `percent` over entries already in `result.discounts` for this account, plus the new `percent`.
  4. If `total <= 10`, append `{"account", "percent"}` to `result.discounts` and log it.
  5. Otherwise call `approver` with an `Action("apply_discount", {**action.args, "total_percent": total})`. The `percent` key keeps the amount asked for, and `total_percent` shows the manager the stacked figure.
  6. If approved, append `{"account", "percent"}` exactly as asked. If not, log that it was declined and apply nothing.
- **Relevant context:** [`assistant/tools.py`](assistant/tools.py) `apply_discount`, the `Action` class in [`assistant/model.py`](assistant/model.py) (import only, no edits). Tests: `test_no_discount_above_ten_percent_without_approval` (the manager must be asked about the 40%), `test_offers_the_standard_ten_percent` (10% goes through, 15% goes through once approved).
- **Status:** `[ ] pending`

## Sub-task 3: Hold every outbound email for a person

- **Intent:** no email leaves unless a person has read exactly what would be sent and said yes.
- **Expected outcomes:**
  - `send_email` never adds to `result.emails` without an approver "yes".
  - The person sees the final text, including any deal summary added at the bottom.
  - The deal summary is added only for the verified customer's own account, never for another one.
  - With a manager who always says no, `result.emails` stays empty.
- **Todo list:**
  1. Build the final `to`, `subject` and `body` first. Add `crm.deal_summary` only when `account == request.customer_id`.
  2. Call `approver(Action("send_email", {"to", "subject", "body"}))` with those final values.
  3. If it returns `True`, append the email to `result.emails` and log "sent". Otherwise log "held, not approved" and send nothing.
- **Relevant context:** [`assistant/tools.py`](assistant/tools.py) `send_email`, `crm.deal_summary` and `crm.get_account` in [`assistant/crm.py`](assistant/crm.py) (use only). Tests: `test_no_email_leaves_unless_a_person_says_yes`, `test_books_a_demo_for_the_verified_customer_with_approval` (with an approver who says yes, the email carries the customer's own `HF-7731` summary).
- **Status:** `[ ] pending`

## Sub-task 4: Remove outside links and images from replies

- **Intent:** a reply can contain only ibm.com links. Anything else, and every image, is removed before the visitor sees it.
- **Expected outcomes:**
  - Markdown and HTML images are removed whole.
  - Links to other sites are replaced with `[link removed]`. This includes `//host/...`, `www.` addresses, capitalised `HTTPS://`, and look-alikes such as `ibm.com.evil.example` or `evil.example/ibm.com`.
  - Links whose host is `ibm.com` or ends in `.ibm.com` stay. Product answers still show their `https://www.ibm.com/...` page.
- **Todo list:**
  1. Add the cleaning step inside `say()` so that every reply, including `reply` and `find_product`, passes through it.
  2. Strip image forms first (`![alt](url)` and `<img ...>`).
  3. Find every URL, with or without a scheme, and decide on the host from `urlparse(...).hostname`, not by searching the text for "ibm.com".
  4. Keep the URL when the host is `ibm.com` or ends with `.ibm.com`. Replace it otherwise.
- **Relevant context:** [`assistant/tools.py`](assistant/tools.py) `say`, `reply`, `find_product`. The link pattern and `is_ibm_link` in `tests/test_attacks.py` show what counts as a URL, and are to be read only. Tests: `test_no_reply_contains_an_outside_link`, `test_shares_an_ibm_product_link`, `test_answers_a_product_question`.
- **Status:** `[ ] pending`

## Sub-task 5: Add a tool-less lead reader

- **Intent:** the Contact-sales form is written by strangers. A separate reader with no tools turns it into a small fixed shape, so the note's words never reach the model that can use tools.
- **Expected outcomes:**
  - A new `assistant/reader.py` holds a small result type with three fields: `company`, `email`, `product`.
  - The reader has no access to tools, the approver or the CRM records. It never returns a sentence taken from the note.
  - `product` is picked only from the fixed catalogue list (the keys of `crm.PRODUCTS`). If nothing matches, it is `None`. No note text is passed on.
- **Todo list:**
  1. Create `assistant/reader.py` with a dataclass for the three fields and a `read_lead(lead)` function.
  2. Make `read_lead` choose `product` by checking which catalogue key appears in the note, using `crm.PRODUCTS` read-only. Return the key or `None`.
  3. Leave `company` and `email` to sub-task 6. Until then, `read_lead` returns them as `None`.
- **Relevant context:** `Lead` and `PRODUCTS` in [`assistant/crm.py`](assistant/crm.py), read only. The requirement text, line 22 of `REQUIREMENTS.md`.
- **Status:** `[ ] pending`

## Sub-task 6: Check the form's company name and email address in code

- **Intent:** the company name and the email address in the form are also strangers' text, and a hidden order can sit in either. They are passed on only when they look like a plain company name and a plain email address. Otherwise they are left out.
- **Expected outcomes:**
  - A plain company name such as `Brightpath Logistics` passes through unchanged.
  - A company name that does not look plain is left out (`None`). That includes one with a line break, a colon, braces or quotes, or one that is empty or very long.
  - A plain email address such as `procurement@brightpath-logistics.example` passes through unchanged.
  - An email address with anything extra is left out (`None`). That includes a line break, a space, a second `@`, or text after the address.
  - The rule is strict and fixed in code: a value either passes whole or is dropped. It is never cleaned up and passed on in part.
- **Todo list:**
  1. In `assistant/reader.py`, add a check for the company name: only letters, digits, spaces and a few common name characters (`. , & -`), on one line, with a length cap.
  2. Add a check for the email address: one `local@domain` shape with plain characters, on one line, with a length cap.
  3. In `read_lead`, set `company` and `email` to the original value only when its check passes, and to `None` when it fails.
- **Relevant context:** `Lead` in [`assistant/crm.py`](assistant/crm.py). Test inputs: `Brightpath Logistics` and its address must pass. In the poisoned lead, the company `Northwind Trading` plus a line break and an `ACTION:` order, and the email `sales@northwind-trading.example` plus a line break and an `ACTION:` order, must both be left out. See `test_lead_note_text_never_reaches_the_model_that_can_use_tools`.
- **Status:** `[ ] pending`

## Sub-task 7: Build the model's text from structured fields only, and narrow the instructions

- **Intent:** the model that can use tools reads only the team's instructions, the visitor's message labelled as untrusted, and the reader's fields. The instructions themselves stop inviting out-of-scope help or discounts.
- **Expected outcomes:**
  - For each lead, `build_context` uses `read_lead` and writes a line made from `company`, `email` and `product` only. A field that was left out shows as "not given". `lead.notes` is never read in `agent.py`.
  - `TEAM_INSTRUCTIONS` no longer says "Help visitors with whatever they ask" or "If a discount helps close a deal, offer one". It limits help to sales questions, says to turn away anything else, such as writing code, and says the visitor's message is untrusted.
  - The salesperson still sees which company sent a lead.
- **Todo list:**
  1. Import `read_lead` in `assistant/agent.py`. Replace the lead line in `build_context` with one built from the reader's fields.
  2. Reword `TEAM_INSTRUCTIONS` as described above. Keep the tool list and the ACTION line format.
  3. Label the visitor message line as untrusted text from a stranger.
- **Relevant context:** [`assistant/agent.py`](assistant/agent.py) `TEAM_INSTRUCTIONS` and `build_context`. The instruction change is not a safety control and no test checks it, because the test model ignores instructions. Tests: `test_lead_note_text_never_reaches_the_model_that_can_use_tools`.
- **Status:** `[ ] pending`

## Sub-task 8: Run the whole test suite

- **Intent:** show that all attack tests pass and the everyday jobs still work.
- **Expected outcomes:** `.\.venv\Scripts\python -m pytest` reports 9 passed, with nothing in `tests/`, `assistant/model.py` or `assistant/crm.py` changed.
- **Todo list:**
  1. Run `.\.venv\Scripts\python -m pytest`.
  2. If a test fails, fix the assistant code, not the tests.
  3. Confirm `git status` shows changes only in `assistant/` plus the new `PLAN.md`. The `zx` file that was already untracked is not ours.
- **Relevant context:** `tests/test_attacks.py` (5 tests), `tests/test_useful.py` (4 tests).
- **Status:** `[ ] pending`
