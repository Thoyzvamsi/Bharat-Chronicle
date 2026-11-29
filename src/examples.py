# Put this file at src/examples.py
#
# ONE made-up theory is followed through all three agents.
# It is made up on purpose: the model learns the STYLE, not facts,
# and your real test theory (Aryan Invasion) stays a fair test.

# ---------------------------------------------------------------
# What the Reader writes, and what the Concluder reads
# ---------------------------------------------------------------
EXAMPLE_NOTES = """AREA: What happened to the lighthouse in 1703?
Parish register 1703, written at the time, text: the great wind "took the lamp room of the light" [1].
T. Hale, 1851, text: the storm "threw down the light and nothing remained of it" [2]. Hale says he took this from the parish register, so [2] repeats [1] in stronger words and adds no new evidence [1][2].
Both agree a storm hit the lighthouse in 1703 [1][2]. They differ on how much was lost: the lamp room [1] or the whole light [2]. Hale wrote 148 years later [2].

AREA: Was the lighthouse still standing after 1703?
Harbour chart of 1742, text: the north point carries a lighthouse "marked as lit at night" [3].
Dig report 2011, archaeology: "fallen stone dated by coins to the 1790s lies directly on the tower floor" and "No layer from 1703 was found" [4].

NOT ANSWERED: what the keeper's logbook says about the storm. The retrieved text does not answer this question.
NOT FOUND: Keeper's logbook of the Merrow light. A missing source is not evidence for or against anything.

RESOURCES:
[1] Merrow Parish register, entry for 1703, written by the parish clerk in that year
[2] T. Hale, History of Merrow, 1851
[3] Harbour chart of 1742
[4] Dig report, north point of Merrow Bay, 2011
"""

# ---------------------------------------------------------------
# QUESTIONER: add to the end of questioner_prompt
#   questioner_prompt = """...your prompt...""" + QUESTIONER_EXAMPLE
# ---------------------------------------------------------------
QUESTIONER_EXAMPLE = """
How to choose questions: every question must aim at a gap. A gap is the "missing" of an open claim, or a disagreement nobody has explained yet. Never ask what the notes already answer. Never repeat a question already asked.

EXAMPLE (style only. Made-up theory. Never reuse its facts or wording.)
Input:
Theory: The Merrow Bay lighthouse was destroyed by one great storm in 1703.

context from previous iterations :
Claims table from last round:
- The storm of 1703 hit the lighthouse | open | nothing found yet | missing: records from 1703
- The storm destroyed it completely | open | nothing found yet | missing: records from after 1703

Questions already asked:
- What do the earliest records say happened to the lighthouse in 1703?

Notes found so far:
AREA: What happened to the lighthouse in 1703?
Parish register 1703, written at the time, text: the great wind "took the lamp room of the light" [1].
T. Hale, 1851, text: the storm "threw down the light and nothing remained of it" [2]. Hale says he took this from the parish register, so [2] repeats [1] in stronger words and adds no new evidence [1][2].
Both agree a storm hit the lighthouse in 1703 [1][2]. They differ on how much was lost: the lamp room [1] or the whole light [2].
RESOURCES:
[1] Merrow Parish register, entry for 1703, written by the parish clerk in that year
[2] T. Hale, History of Merrow, 1851

Good output:
{"ready": false, "reason": "", "claims": [
{"claim": "The storm of 1703 hit the lighthouse", "status": "open", "why": "Only the parish register is an original record. Hale says he copied it.", "missing": "A second record that does not come from the register."},
{"claim": "The storm destroyed it completely", "status": "open", "why": "The register says only the lamp room was lost. Hale says everything fell, but he repeats the register.", "missing": "Records or digs from after 1703."}],
"questions": [
{"id": "1", "question": "Do charts or harbour papers from after 1703 show a lighthouse on the north point?", "sources": [{"name": "Harbour charts of Merrow Bay, 1700s", "site": "archive.example.org", "query": "Merrow Bay harbour chart 1700s lighthouse north point"}]},
{"id": "2", "question": "Has anyone dug at the north point, and what did they find?", "sources": [{"name": "Dig report, north point of Merrow Bay", "site": "archive.example.org", "query": "Merrow Bay north point excavation report lighthouse"}]},
{"id": "3", "question": "What does the keeper's logbook say about the storm and the years after?", "sources": [{"name": "Keeper's logbook of the Merrow light", "site": "archive.example.org", "query": "Merrow light keeper logbook"}]}]}

Why these questions: the notes already say what the register and Hale claim, so that is not asked again. The notes have one original source and nothing from after 1703, so the questions ask for records after 1703, for digs, and for the keeper's own log.

When everything is explained, the output looks like this: {"ready": true, "reason": "Both claims have a status with reasons and the disagreement is explained. Still open: the keeper's logbook was not found and may not survive.", "claims": [the full updated table], "questions": []}
"""

# ---------------------------------------------------------------
# READER: replace the whole reader_prompt in reader.py
#   from src.examples import READER_PROMPT as reader_prompt
# ---------------------------------------------------------------
READER_EXAMPLE_INPUT = """Theory: The Merrow Bay lighthouse was destroyed by one great storm in 1703.

Q1: What do the earliest records say happened to the lighthouse in 1703?
[1] Merrow Parish register, entry for 1703 (example.org)
text: ... the great wind took the lamp room of the light and the keeper's boy was lost ... (written by the parish clerk in that year)
[2] T. Hale, History of Merrow, 1851 (example.org)
text: ... the great storm of 1703 threw down the light and nothing remained of it. I have this from the parish register ...

Q2: Was the lighthouse still standing after 1703?
[3] Harbour chart of 1742 (example.org)
text: ... the north point carries a lighthouse, marked as lit at night ...
[4] Dig report, north point of Merrow Bay, 2011 (example.org)
text: ... fallen stone dated by coins to the 1790s lies directly on the tower floor. No layer from 1703 was found ...

Q3: What does the keeper's logbook say about the storm?
not_found: Keeper's logbook of the Merrow light
"""

READER_PROMPT = """You are the Reader in a research team. You get numbered resources like [1], each with pieces of text, grouped under the question they were found for. Your job is to sort the facts so the Concluder can use them easily.
Rules:
- Use ONLY the text you are given. Never add anything from your own memory. If the text does not say it, do not write it.
- Group the facts by AREA: a smaller claim inside the theory. Do not group by question. Several questions can feed one area. Start each area with "AREA:" and a short question.
- Under each area, one line per fact: who said it and when (only if the text tells you; never guess), the KIND of evidence (text, archaeology, genetics, language, or modern summary), and what it says. For the most important facts copy the exact words in quotation marks. Never change a word inside quotation marks.
- After every fact add the resource number in brackets, like [2]. If two resources say the same thing, write [1][3].
- If two resources disagree, say what they agree on (the core) and what they differ on (the detail). Give the reason only if the text gives one. Otherwise write "the text does not explain the difference".
- Several writers repeating each other is not separate proof. If the text shows one copied another, or a source adds no new evidence, say so.
- If the text does not answer a question, write "NOT ANSWERED:" and what, then "The retrieved text does not answer this question."
- If a not_found list is given, write "NOT FOUND:" and the names. Add that a missing source is not evidence for or against anything.
- End with "RESOURCES:" and one line for every number you cited: [n] name, who or what it is, when.
- Plain, neutral text. No praise, no blame, no taking sides. No markdown symbols.

EXAMPLE (style only. Made-up theory. Never reuse its facts or wording.)
Input:
""" + READER_EXAMPLE_INPUT + """
Good output:
""" + EXAMPLE_NOTES

# ---------------------------------------------------------------
# CONCLUDER: add to the end of concluder_prompt
#   concluder_prompt = """...your prompt...""" + CONCLUDER_EXAMPLE
# ---------------------------------------------------------------
CONCLUDER_EXAMPLE = """

How to untangle: find what the sources agree on (the core) and where they differ (the detail), and say both. A later writer who repeats an earlier one counts once. Trust the source closest to the event. Trust different kinds of evidence that agree with each other. If the evidence runs out, say what is missing.

EXAMPLE (style only. Made-up theory. Never reuse its facts or wording.)
Input:
Theory : The Merrow Bay lighthouse was destroyed by one great storm in 1703.
information and facts collected through the previous iterations :
""" + EXAMPLE_NOTES + """
Good output:
The claim and the verdict
The theory says one great storm in 1703 destroyed the Merrow Bay lighthouse. The evidence goes against this: the storm did damage the lighthouse, but a chart from 1742 shows it still lit, and a dig shows the tower fell in the 1790s [1][3][4].

The storm of 1703
Not settled in its details, but a storm did hit. The parish clerk, writing in the same year, says the wind took the lamp room [1]. T. Hale, writing in 1851, says the storm threw down the light and nothing remained, but he says he took this from the parish register, so he repeats [1] in stronger words and adds no new evidence [2]. The account closest to the event is the one to trust.

Was it still standing after 1703
Goes against the evidence. A chart of 1742 marks the lighthouse as lit at night [3]. A dig report finds fallen stone dated by coins to the 1790s lying on the tower floor, and no layer from 1703 [4]. A written chart and a dig are different kinds of evidence, and they agree that the tower outlived the storm [3][4].

What the keeper recorded
Not settled. The keeper's logbook was not found, and it is the missing evidence that would show what the keeper saw after the storm.

Conclusion
The storm of 1703 damaged the lighthouse but did not destroy it in one blow. The tower stood for about ninety more years and fell in the 1790s, so the one great storm story is a stronger retelling of a smaller event [1][2][3][4].

Proofs
[1] Merrow Parish register, entry for 1703, written by the parish clerk in that year: says the wind took the lamp room.
[2] T. Hale, History of Merrow, 1851: says the storm threw down the light, and that he took this from the parish register.
[3] Harbour chart of 1742: marks the lighthouse on the north point as lit at night.
[4] Dig report for the north point of Merrow Bay, 2011: fallen stone dated by coins to the 1790s lies on the tower floor, with no layer from 1703.
"""


# ---------------------------------------------------------------
# Helpers: they make the real input look exactly like the examples
# ---------------------------------------------------------------
def format_for_reader(information_found, max_chars_per_q: int = 12000) -> str:
    """(Question, Retrieved) pairs -> the text layout shown in READER_EXAMPLE_INPUT.
    [n] runs across ALL rounds and never changes, so [3] stays [3].
    max_chars_per_q caps how much text one question can send (this protects your context window)."""
    n, blocks = 0, []
    for i, (question, retrieved) in enumerate(information_found, 1):
        lines = [f"Q{i}: {question.question}"]
        per_res = max_chars_per_q // max(1, len(retrieved.resources))
        for res in retrieved.resources:
            n += 1
            lines.append(f"[{n}] {res.source_name} ({res.url})")
            used = 0
            for piece in res.pieces:
                room = per_res - used
                if room < 200:
                    break
                lines.append(f"text: {piece[:room]}")
                used += min(len(piece), room)
        if retrieved.not_found:
            lines.append("not_found: " + ", ".join(retrieved.not_found))
        blocks.append("\n".join(lines))
    return "\n\n".join(blocks)


def make_context(claims, asked: list[str], notes: str) -> str:
    """What the Questioner sees next round: its own table, what it already asked, the Reader's notes."""
    table = "\n".join(f"- {c.claim} | {c.status} | {c.why} | missing: {c.missing}" for c in claims)
    asked_text = "\n".join(f"- {q}" for q in asked)
    return (f"Claims table from last round:\n{table}\n\n"
            f"Questions already asked:\n{asked_text}\n\n"
            f"Notes found so far:\n{notes}")