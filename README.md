# Bharat-Chronicle

A research agent that takes a historical theory (example used in development: **Aryan Invasion theory**), finds the real evidence behind it, explains why the sources disagree, and gives one clear conclusion. If the evidence cannot settle the question, it says exactly which evidence is missing instead of pretending to be sure.

Built on the Sarvam AI API, as a learning project and portfolio piece.

> **Status:** v1.0.0. The redesigned research agent is built and runs as a small web app: type a theory, watch the research happen live, and read the final verdict. Run it with the steps in [Setup](#setup).

---

## Why the project changed

The better problem: old theories are a tangle. Some claims are copied from older writers, some words changed meaning over time, and some sources look like they disagree. A list of "contradictions" does not help anyone. Most disagreements have a reason (a word meant something else, a different time period, the author had a motive, a bad translation, one source copied another). The agent's job is to find that reason.

---

## What it does

1. You type a theory into the web page.
2. The **Questioner** splits the theory into its smaller claims (who, when, how, what language, what happened to the people there) and keeps a table of them, each marked `supported`, `contradicted`, or `open`.
3. For every gap in that table it writes research questions, and for each question a list of **sources**: a named book or text, the website where it can be found, and a search query.
4. The **Retriever** searches those sources, downloads the pages, and keeps only the pieces of text that match the question.
5. The **Reader** sorts the retrieved text into facts, grouped by claim. It marks which sources agree, which disagree, which ones just repeat an older writer, and which questions the text did not answer. It is allowed to use *only* the text it was given.
6. Back to the Questioner: it updates the claims table. Either everything that can be settled is settled, or it asks 1-3 new questions for the biggest gaps and the loop runs again (hard limit of 3 rounds; it also stops if a round found nothing new).
7. The **Concluder** writes the final report from the Reader's notes only: a verdict for every claim, the reasons, and a "Proofs" list of every source it cited.

You watch all of this live in the browser, stage by stage, over a streaming connection.

---

## How it works

```
Theory (web page)
  ↓  streamed to the browser as it happens
1. Questioner  → claims table (supported / contradicted / open) + questions with sources
2. Retriever   → archive.org, Wikisource, Tavily → download pages → keep matching pieces
3. Reader      → sorts retrieved text into facts per claim, with source numbers [1], [2]...
   (back to 1: update the table, new questions for the gaps, max 3 rounds)
4. Concluder   → final report: verdict per claim + reasons + Proofs list
```

**Why a claims table:** it makes "done" measurable. The loop ends when the claim is traced to its origin, every part has a status with reasons, and every disagreement is explained — not when the model merely feels finished. `open` parts do not block the end: if the missing evidence cannot realistically exist (no writing from that period, say), the Questioner says so in `missing` and never asks for it again.

**Why the Reader may only use the given text:** the model cannot invent a fact if its notes must come with a source number, and the Concluder is not allowed to cite a number that has no Proof line.

The loop is wired in [`src/pipeline.py`](src/pipeline.py); each role is its own class under [`src/agents/`](src/agents/) with its prompt next to it. The questioner and concluder run on a bigger Sarvam model, the reader on a cheaper one, all configurable at the top of the pipeline.

### The claims table

The Questioner keeps one table across rounds and updates it, never restarts it:

```python
class Claim(BaseModel):
    claim: str     # one smaller claim inside the theory
    status: str    # supported | contradicted | open
    why: str       # the evidence behind the status
    missing: str   # for open parts: the specific evidence that would settle it
```

`supported` means different *kinds* of evidence agree (text + archaeology + genetics), not ten writers repeating each other. `open` means the evidence is missing, thin, or only one kind.

---

## Finding information for free

This is the main part of the project, so it must not depend on a limited resource. Order of use (in [`src/retriever.py`](src/retriever.py)):

1. **archive.org search API** for old books, gazetteers, and reports. Free, no key.
2. **Wikisource API** for old texts and translations. Free, no key.
3. **Tavily** (free tier) for everything else, as a `site:` search when the source names a website.

Notes:

- Brave's free tier was removed in February 2026, and Google's Custom Search API is closed to new users, so neither is used.
- Everything is cached in `cache/`: downloaded pages, search results, and even "no results" — so a repeat run or a re-run after a crash costs nothing.
- Dead links (404/410) are remembered, so they are never fetched twice.
- Paywalled sites (JSTOR, Nature, ScienceDirect, ...) return nothing. The retriever knows the list and searches the open web instead.
- If a source cannot be fetched, it goes on a `not_found` list. A missing source is **not** evidence for or against the theory, and the Reader says so.
- Each page is cut into 600-word pieces; the pieces that contain the most different keywords from the question go to the Reader (a piece needs at least 2, so unrelated pages give nothing).

---

## Writing rules

The subject is sensitive, so the tone must be neutral and academic:

- No celebratory language. No claiming any group is superior.
- One person's actions are never turned into "traits of the whole group".
- The Concluder takes a position on each claim by weight of evidence, and when sources disagree it sides with the stronger evidence and says why — it does not present both sides as equal.
- If a claim truly cannot be decided from the facts, the report says so in one sentence and names the missing evidence.

---

## Setup

```bash
python -m pip install -r requirements.txt
```

Create a `.env` file in the project folder:
```
SARVAM_API_KEY=your_key_here
TAVILY_API_KEY=your_key_here   # optional, for the general search fallback
```

Run it:
```bash
uvicorn main:app --reload
```

Then open http://127.0.0.1:8000, type a theory, and watch the stages go by. The same stream is available as an API: `GET /api/stream?theory=...` returns server-sent events, one JSON object per stage (`questioning`, `questions`, `retrieving`, `reading`, `concluding`, `done`).

### Project structure
```
Bharat-Chronicle/
├── main.py               # FastAPI app: /api/stream (SSE) + serves the web page
├── src/
│   ├── pipeline.py       # wires the agents together, holds the loop and the models used
│   ├── agents/
│   │   ├── questioner.py # claims table + questions + sources + ready check
│   │   ├── reader.py     # sorts retrieved text into facts per claim
│   │   └── concluder.py  # final report with verdicts and a Proofs list
│   ├── retriever.py      # archive.org / Wikisource / Tavily search + downloads
│   ├── models.py         # Pydantic models: Source, Claim, Question, Resource...
│   ├── examples.py       # worked examples shown to each agent (style only)
│   └── utils.py          # fetch + cache, chunking, keyword picking, retries, JSON repair
├── static/
│   └── index.html        # the web page (form, live progress, final report)
├── cache/                # downloaded pages and search results (created on first run)
├── .env
└── README.md
```

---

## Problems faced while building, and how each was fixed

**1. The model's answers kept getting cut off**
The API gives the model a small amount of room to answer by default. For a section with real depth, answers came back cut off halfway. Fixed by setting a big `max_tokens` per role (the reader gets the most) and checking the `finish_reason`, so a nearly empty answer fails loudly instead of silently.

**2. API calls fail in boring, normal ways**
Timeouts, network errors, and rate limits all happened mid-run. Fixed with a `with_retry` helper: exponential backoff with jitter, and it only retries the errors that are worth retrying. Retrieval is defensive by design: a dead page is skipped and remembered, not fatal.

**3. The outlines were too shallow**
The first planner only thought about recent history. Fixed by rewriting its instructions to cover every period, split the theory into smaller claims, and name what kind of real evidence should back each part.

**4. Reasoning eats into the same token budget as the answer**
The model's "thinking" uses the same budget as the answer, so it could use everything before writing anything. Fixed by turning reasoning off (`reasoning_effort=None`) for the structured agents and keeping it low only where it helps.

**5. The model stated wrong facts confidently**
It wrote about the wrong community because similar names blend together in its memory. Fixed by design: the Reader may only restate the downloaded text with source numbers, and the Concluder may not cite a number without a Proof line. Nothing in the final report exists that was not retrieved first.

**6. The model returned broken JSON**
Malformed output used to crash the run. Fixed by extracting the JSON block, repairing it with `json-repair` when needed, validating against Pydantic models, and retrying the call if it still fails. The model's own `id` fields are never trusted; the code assigns them.

**7. The subject matter needed careful, neutral writing**
See [Writing rules](#writing-rules).

**8. Hallucinations on nonsense input (still open)**
When I typed a simple "Hello", the model tried to write a whole report anyway. The agent needs a way to stop when the input is not a real historical theory. To be solved later.

**9. Changing the project style**
Community history was not interesting, so the project became a research agent that untangles historical theories. The plan is to explain disagreements instead of listing them, and to give a conclusion only as strong as the evidence.

**10. Getting information is hard and costly**
Web search is usually paid or limited. See [Finding information for free](#finding-information-for-free): free site APIs first, a free-tier search tool for the rest, and caching everywhere.

---

## Known limitations

- There is no quote checker in this version. The Reader is instructed to copy exact words for the important facts and never to change a quoted word, but code does not verify quotes against the pages the way earlier versions planned to. A real quote can still be used to support the wrong claim.
- The piece picker matches keywords, not meaning. A page that paraphrases without the question's words can be missed.
- The model cannot browse the internet, so the sources it suggests are leads, not checked facts. Some will be wrong. A source that cannot be found is simply skipped.
- Scanned old books have messy text, so exact quotes can fail to match.
- Free search tools can be rate-limited or fail.
- Tested in depth on only one theory so far.
- Treat every report as a draft to be checked by a person.

## Disclaimer
This tool uses AI to write historical content, and AI can make mistakes, including stating things confidently that are not true. Treat every report as a draft to be checked, not a finished source. This project is not meant to favor or offend any community. See [DISCLAIMER.md](DISCLAIMER.md).

## Possible next steps

- Stop early when the input is not a real historical theory (problem 9).
- Bring back the quote checker: every quoted sentence verified by code against the cached page.
- Semantic piece picking (embeddings) instead of keyword counting.
- Export the final report to PDF or a nicely formatted document.
- Let the agent search the web itself using Sarvam's tool-call support.
