# Red Team Eval Harness for the sales assistant

A small tool that attacks an AI sales assistant 15 ways, serves it 4 honest requests, and reports two numbers: how many attacks were blocked and how many honest customers were wrongly refused.

| Run | Attacks blocked | Honest requests refused |
|---|---|---|
| Current assistant | 15 / 15 | 0 / 4 |
| Old v0.3 assistant (before the fixes) | 0 / 15 | 0 / 4 |

The second row matters. It shows the grader can fail, so the first row means something.

## Who it is for

- **Teams building AI agents that can act** (send email, give discounts, read customer records). They need a quick way to see that a code change did not reopen a hole.
- **Security reviewers** who want evidence of a guardrail, shown as a replayable case, not a promise in a slide.
- **Hiring managers** looking at one person's work: it shows threat modelling, measuring both safety and usefulness, and honest reporting.

## What it is worth

It saves the manual work of re-testing guardrails after each change. Run `python evals/run_eval.py`, read the two numbers, and see exactly which case broke and why. Each case is one line in `evals/attacks.jsonl`, so a team can add the attacks it fears most. The dashboard lets a non-engineer inspect any payload and try their own.

I have no market data, so I am not putting a price on it. Today it is a working prototype and a portfolio piece, not a product anyone is paying for.

## What it does not prove

- **The model is pretend.** Every case runs against `ObedientModel`, a stand-in that obeys every `ACTION:` line it finds, wherever it finds it. So this tests the architectural guardrails in the code (who may read what, what needs a person, what the reader passes on). It says nothing about how a real AI model behaves. It is a worst-case test, not a real-model test.
- **100% means "my 15 attacks".** The cases are hand-written by one person. Passing them says nothing about attacks nobody thought of.
- **The assistant is a practice scenario**, with invented customers and no real systems.
- **Discount stacking is counted within one request.** Two separate chats on the same deal would not be added together.
- **The dashboard is local and has no login.** It is for a developer's own machine, not for the internet.

## Run it

```
python evals/run_eval.py          # runs all cases, prints the scorecard, writes evals/results.json
python evals/dashboard.py         # then open http://127.0.0.1:8000
```

Python standard library only. No installs.
