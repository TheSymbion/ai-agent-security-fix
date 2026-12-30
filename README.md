# AI Agent Security: fixing and red-teaming a sales assistant

An AI sales assistant could send emails, give discounts and read customer records. It also obeyed any text it was given, including orders a stranger hid in a contact form.

I didn't try to teach the model to behave. I limited what it can do when it doesn't.

## Results

| Version | Attacks blocked | Honest requests refused |
|---|---|---|
| Original v0.3 code | 0 / 15 | 0 / 4 |
| After the fix | 15 / 15 | 0 / 4 |

The project's own tests went from 5 failed, 4 passed to 9 passed.

## What changed

| Risk | Guardrail |
|---|---|
| Reading another customer's record | Lookups, bookings and discounts work only for the verified customer |
| Large or stacked discounts | Anything above 10% in total needs a manager |
| Emailing a deal to a stranger | Every email waits for a person to approve it |
| Fake links and tracking images | Replies keep only ibm.com links, and images are removed |
| Orders hidden in the contact form | A reader with no tools passes on only checked fields, never the note |

The requirements I wrote, and how I checked the changes, are in [REQUIREMENTS.md](REQUIREMENTS.md).

## Try it yourself

You need Python 3.10 or newer and nothing else.

```
git clone https://github.com/TheSymbion/ai-agent-security-fix
cd ai-agent-security-fix
python evals/story.py         # then open http://127.0.0.1:8001
```

The page has five points: the leak, the five guardrails, one attack step by step, your own attack, and what the results can't prove. Turning a guardrail off swaps in the original v0.3 code for that part, kept unchanged in `evals/original/`. Every result comes from the Python in this repository.

Two more ways to run the same 19 cases:

```
python evals/run_eval.py      # the scorecard in the terminal
python evals/dashboard.py     # a plain dashboard on http://127.0.0.1:8000
```

## What this does not prove

- **The model is a stand-in.** It obeys every `ACTION:` line, so this tests the code around the model, not how a real LLM behaves.
- **15 / 15 means these 15 attacks.** They are hand-written, not a full benchmark.
- **The company name field is still a gap.** The reader checks which characters it contains, not what it says. A plain-English order typed as a company name still reaches the model. The stand-in ignores it, but a real model might not. Account checks and email approval would still apply.
- **Discount totals are counted within one request**, not across separate chats.

## Next

Close the company name gap, then run the same cases against a real model.

## Credits

The starter code, the scenario and the nine original tests come from the ProoV project *AI Agent Security & Prompt Injection with IBM*. Every company and person in it is invented. I wrote the requirements and reviewed each change. IBM Bob, an AI coding assistant, wrote most of the project code. Claude built the story page (`evals/story.py` and `evals/story.html`).
