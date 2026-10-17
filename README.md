# BharatChronicle

A research agent that takes a historical theory (example used in development: **Aryan Invasion theory**), finds the real evidence behind it, explains why the sources disagree, and gives one clear conclusion. If the evidence cannot settle the question, it says exactly which evidence is missing instead of pretending to be sure.

Built on the Sarvam AI API, as a learning project and portfolio piece.

> **Status:** redesign in progress. Version 1 (a community history writer) is built. The new design below is being built step by step. See the [Build plan](#build-plan).

---

## Why the project changed

The better problem: old theories are a tangle. Some claims are copied from older writers, some words changed meaning over time, and some sources look like they disagree. A list of "contradictions" does not help anyone. Most disagreements have a reason (a word meant something else, a different time period, the author had a motive, a bad translation, one source copied another). The agent's job is to find that reason.

---

## What it does

1. You give it a theory name.
2. The **Planner** writes research questions. The questions ask: what exactly is claimed, who first said it and on what basis, what the key words originally meant, what evidence exists (texts, archaeology, genetics, language), and how later writers changed the claim.
3. Each question comes with **sources**: a named book, text, or page, the website where it can be found, and a search query to find it.
4. The **Searcher** downloads those pages. The **Reader** pulls out facts, each with an exact quote.
5. The **Quote Checker** deletes any fact whose quote is not really on the page.
6. The **Untangler** takes facts that disagree and explains why they disagree.
7. The Planner looks at what we have. Either it is ready to conclude, or it adds new questions and the loop runs again (with a hard limit on rounds and cost).
8. The **Writer** writes the final report using only the checked facts.

---

## How it works

```
Theory
  ↓
1. Planner       → makes questions (and sources for each)
2. Searcher      → runs the source queries, downloads pages
3. Reader        → pulls out facts, each with an exact quote
4. Evidence table (SQLite) → every fact + quote + URL
5. Quote Checker → is the quote really on that page? If not, delete it
6. Untangler     → finds facts that disagree, explains why
7. Planner again → done, or new questions (go back to step 2)
8. Writer        → final report, only from the evidence table
```

**Why an evidence table and not plain text answers:** the model cannot invent a fact if every fact needs a real quote from a real page. It also keeps the loop short, because we pass facts around instead of whole pages.

### Evidence table

Old texts like the Rigveda have no known author and no exact year. So the table separates the page we actually read (always has a source) from the old text it talks about (may have no author, and its date is itself disputed).

```python
class Fact(BaseModel):
    claim: str
    quote: str                         # exact words from the page
    url: str
    read_in: str                       # page we read, e.g. "Griffith translation"
    old_text: str | None = None        # e.g. "Rigveda 10.90"
    old_text_date: str | None = None   # e.g. "c. 1500-1000 BCE (disputed)"
    kind: str                          # inscription, literary_text, colonial_record,
                                       # oral_tradition, modern_scholarship
    question_id: str
    copied_from: str | None = None     # many old writers just repeated each other
```

`copied_from` matters: ten writers repeating one older writer are one piece of evidence, not ten.

### When does the loop stop?

The Planner says "ready" only if all three are true:

- The claim is traced back to where it first came from.
- Every disagreement has an explanation, or a named piece of missing evidence.
- The answers form one consistent story.

Otherwise it adds 1-3 new questions for the biggest gaps. It never repeats an old question. The code also stops after a fixed number of rounds and a fixed search budget.

---

## Finding information for free

This is the main part of the project, so it must not depend on a limited resource. Order of use:

1. **archive.org search API** for old books, gazetteers, and reports. Free, no key.
2. **Wikisource API** for old texts and translations. Free, no key.
3. **A general search tool** for everything else: Tavily's free tier (about 1,000 credits a month at the time of writing, check their pricing page) or `ddgs` (free, but can be rate-limited).

Notes:

- Brave's free tier was removed in February 2026, and Google's Custom Search API is closed to new users, so neither is used.
- Cache every downloaded page **and** every search result by query, so repeat runs cost nothing.
- Keep a counter that stops the loop before the monthly search limit is reached.
- Paywalled sites (like JSTOR) return nothing. Skip them.
- If a source cannot be fetched, mark it "not found" and try the next one. A missing source is **not** evidence for or against the theory.
- Each page is cut into pieces, the best pieces for the question are picked (BM25), and only those go to the Reader.

---

## Writing rules

The subject is sensitive, so the tone must be neutral and academic:

- No celebratory language. No claiming any group is superior.
- One person's actions are never turned into "traits of the whole group".
- Disputed claims are written as reported claims, with who said it.
- The agent does not pick a side because a conclusion is wanted. If the evidence does not settle it, the report says so and names what is missing.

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
python src/main.py
```

### Project structure
```
BharatChronicle/
├── src/
│   ├── main.py           # wires everything together, holds the prompts
│   ├── planner.py        # Planner (questions + ready/not ready)
│   ├── searcher.py       # planned: archive.org, Wikisource, general search, cache
│   ├── reader.py         # planned: pulls facts + quotes out of pages
│   ├── evidence.py       # planned: SQLite table + quote checker
│   ├── untangler.py      # planned: explains disagreements
│   ├── writer.py         # Writer (being changed to use only the evidence table)
│   ├── fact_checker.py   # version 1 only, replaced by the quote checker
│   └── utils.py          # shared JSON-parsing helper
├── .env
└── README.md
```

---

## Build plan

- [ ] **Step 1:** one question → search → download page → extract facts with quotes (no loop)
- [ ] **Step 2:** save facts to SQLite and add the quote checker
- [ ] **Step 3:** add the Planner loop with a round limit and a cost limit
- [ ] **Step 4:** add the Untangler (the hard part, test it alone first)
- [ ] **Step 5:** Writer, then test on 3 theories where experts already know the answer and check if the agent matches

---

## Problems faced while building, and how each was fixed

**1. The model's answers kept getting cut off**
The API gives the model a small amount of room to answer by default. For a section with real depth, answers came back cut off halfway. Fixed by setting a bigger `max_tokens` on every call.

**2. One slow API call was blocking everything else**
The program waited on one call before doing anything else. Fixed by splitting the work into small independent tasks and running them at the same time with `asyncio`. A semaphore limits how many run at once.

**3. The outlines were too shallow**
The first Planner only thought about recent history. Fixed by rewriting its instructions to cover every period and to name what kind of real evidence should back each part.

**4. Reasoning eats into the same token budget as the answer**
The model's "thinking" uses the same budget as the answer, so it could use everything before writing anything. Fixed by turning reasoning off for simple tasks and by retrying with a growing budget (`[3000, 5000, 8000]`).

**5. The model stated wrong facts confidently**
It wrote about the wrong community because similar names blend together in its memory. Version 1 fixed this with a web-search Fact Checker. The new design goes further: every fact needs an exact quote from a real page, and the quote is checked by code.

**6. Code written in a notebook had hidden bugs**
Running cells out of order and copy-paste mistakes hid bugs. Moving to proper `.py` files exposed and fixed them.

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

- The model cannot browse the internet, so the sources it suggests are leads, not checked facts. Some will be wrong. A source that cannot be found is simply skipped.
- Scanned old books have messy text, so exact quotes can fail to match.
- Free search tools can be rate-limited or fail.
- Tested in depth on only one theory so far.
- The model can still make mistakes the quote checker does not catch (for example, a real quote used to support the wrong claim). Treat every report as a draft to be checked by a person.

## Disclaimer
This tool uses AI to write historical content, and AI can make mistakes, including stating things confidently that are not true. Treat every report as a draft to be checked, not a finished source. This project is not meant to favor or offend any community. See [DISCLAIMER.md](DISCLAIMER.md).

## Possible next steps

- Stop early when the input is not a real historical theory (problem 8).
- Let the agent search the web itself using Sarvam's tool-call support.
- Export the final report to PDF or a nicely formatted document.