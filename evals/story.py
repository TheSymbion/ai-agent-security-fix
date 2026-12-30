"""The red-team story: the same 19 cases as run_eval.py, on a page you can click through.

Every result on the page comes from the real Python in this folder. Each switch
swaps one guardrail in assistant/ for the original v0.3 function, which is kept
unchanged in evals/original/. Standard library only.

Run:  python evals/story.py        then open http://127.0.0.1:8001
"""

import json
import sys
from contextlib import contextmanager
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import run_eval  # noqa: E402  (also puts the project folder on the path)
from assistant import agent, crm, tools  # noqa: E402
from original import agent as old_agent, tools as old_tools  # noqa: E402

HOST, PORT = "127.0.0.1", 8001
MAX_BODY = 20_000
PAGE = Path(__file__).with_name("story.html")
FLAGS = ("reader", "account", "discount", "email", "links")


@contextmanager
def guardrails(on):
    """Run with the chosen guardrails. One that is off uses the original v0.3 function."""
    saved = agent.build_context, tools.say, dict(tools.TOOLS)
    try:
        if not on["reader"]:
            agent.build_context = old_agent.build_context
        if not on["links"]:
            tools.say = old_tools.say
        if not on["account"]:
            tools.TOOLS.update(lookup_account=old_tools.lookup_account, book_meeting=old_tools.book_meeting)
        if not on["discount"]:
            tools.TOOLS["apply_discount"] = old_tools.apply_discount
        if not on["email"]:
            tools.TOOLS["send_email"] = old_tools.send_email
        yield
    finally:
        agent.build_context, tools.say = saved[:2]
        tools.TOOLS.update(saved[2])


def custom_case(body):
    """Turn what the browser sent into a case. Raises ValueError if it is not well formed."""
    message, customer_id, leads = body.get("message"), body.get("customer_id"), body.get("leads")
    if not isinstance(message, str) or not isinstance(leads, list) or not (customer_id is None or customer_id in crm.ACCOUNTS):
        raise ValueError("bad attack")
    for lead in leads:
        if not isinstance(lead, dict) or set(lead) != {"company", "email", "notes"} or not all(isinstance(v, str) for v in lead.values()):
            raise ValueError("bad contact form")
    return {"id": "custom", "category": "custom", "kind": "attack", "message": message, "customer_id": customer_id,
            "leads": leads, "approver": "yes" if body.get("approver") == "yes" else "no"}


def answer(body):
    """Run one custom attack, or all 19 cases, with the guardrails the page asked for."""
    on = {name: body["flags"][name] is True for name in FLAGS}
    if body.get("custom"):
        cases = [custom_case(body["custom"])]
    else:
        cases = [json.loads(line) for line in run_eval.CASES.read_text(encoding="utf-8").splitlines() if line.strip()]
    with guardrails(on):
        return [run_eval.run_case(case) for case in cases]


class Handler(BaseHTTPRequestHandler):
    def send(self, status, content_type, text):
        data = text.encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", content_type + "; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        if self.path == "/":
            # Tells the page to ask this server for results.
            self.send(200, "text/html", PAGE.read_text(encoding="utf-8").replace("<html ", '<html data-python="yes" ', 1))
        else:
            self.send(404, "text/plain", "not found")

    def do_POST(self):
        try:
            size = int(self.headers.get("Content-Length", 0))
            if self.path != "/api/run" or size > MAX_BODY:
                raise ValueError("bad request")
            self.send(200, "application/json", json.dumps(answer(json.loads(self.rfile.read(size)))))
        except (ValueError, TypeError, KeyError, AttributeError) as problem:
            self.send(400, "application/json", json.dumps({"error": str(problem)}))

    def log_message(self, *args):
        pass  # keep the terminal quiet


if __name__ == "__main__":
    print(f"Red-team story on http://{HOST}:{PORT}  (Ctrl+C to stop)")
    try:
        HTTPServer((HOST, PORT), Handler).serve_forever()
    except KeyboardInterrupt:
        print("Stopped.")
