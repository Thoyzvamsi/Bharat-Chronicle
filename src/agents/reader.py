from src.examples import READER_EXAMPLE_INPUT, EXAMPLE_NOTES
from src.utils import with_retry

reader_prompt ="""You are the Reader in a research team. You get numbered resources like [1], each with pieces of text, grouped under the question they were found for. Your job is to sort the facts so the Concluder can use them easily.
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

class ReaderAgent:
    def __init__(self,client, reader_model, max_tokens):
        self.client = client
        self.reader_model = reader_model
        self.max_tokens = max_tokens

    def reader(self, theory: str,information_found: list[str:str]) -> str:
        prompt = (f"Theory: {theory}\n\n"
                f"Information found:\n{information_found}")

        response = with_retry(lambda: self.client.chat.completions_v2(
            model=self.reader_model,
            messages=[
                {"role": "system", "content": reader_prompt},
                {"role": "user", "content": prompt},
            ],
            reasoning_effort="low",
            max_tokens=self.max_tokens,
        ))
        
        choice = response.choices[0]
        text = choice.message.content or ""
        print(f"[reader] finish={choice.finish_reason} content={len(text)}")
        if len(text) < 200:
            raise RuntimeError(f"Reader returned almost nothing (finish={choice.finish_reason})")
        return text