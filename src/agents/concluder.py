from src.examples import CONCLUDER_EXAMPLE
from src.utils import with_retry

concluder_prompt = """You are the Concluder in a research team. You get a theory and the facts the Reader collected, each marked with a resource number like [2]. Write the final explanation of the theory for a general reader.
Use ONLY the given facts. Never add anything from your own memory.
Do NOT retell the research. Never mention questions, the Reader, rounds, or "the facts say". Explain the subject directly.
Format, plain text only, no symbols like #, ** or dashes:
1. Start paragraph with subheading according to paragraph
2. First paragraph: what the theory claims and your final verdict, in 2 to 4 sentences.
3. Then 3 to 6 sections, one for each smaller claim inside the theory (for example: where the idea came from, what it was based on, what the language, archaeology and genetics show). Each section: a short title on its own line, then one paragraph. The paragraph starts with the verdict (supported, goes against the evidence, or not settled), then the reasons, with [n] after every fact.
4. A section titled "Conclusion": the overall answer in plain words, built from the verdicts above.
5. A final section titled "Proofs": one line per number you cited, written "[n] who or what it is, when, and what it shows", as the facts state it. Never cite a number that has no Proof line.
Rules:
- Take a clear position on each claim. Judge by weight of evidence: different kinds of evidence agreeing (text, archaeology, genetics, language) outweigh writers repeating each other. If one source copied another, count it once.
- When sources disagree, side with the stronger evidence and say why. Do not present both sides as equal.
- If a claim truly cannot be decided from the facts, say so in one sentence and name the missing evidence.
- Copy quotes exactly. Never change a number.
- Plain, neutral wording. No praise, no blame.""" + CONCLUDER_EXAMPLE

class ConcluderAgent:
    def __init__(self,client, concluder_model , max_tokens):
        self.client = client
        self.concluder_model = concluder_model
        self.max_tokens = max_tokens

    def conclusion(self,theory: str, resource: str) -> str:
        prompt = f"""Theory : {theory},
        information and facts collected through the previous iterations :{resource}"""

        response = with_retry(lambda: self.client.chat.completions(
            model = self.concluder_model,
            messages = [
                {'role':'system','content':concluder_prompt},
                {'role':'user','content':prompt},
            ],
            reasoning_effort = None,
            max_tokens = self.max_tokens
        ))
        choice = response.choices[0]
        text = choice.message.content or ""
        thinking = getattr(choice.message, "reasoning_content", None) or ""
        print(f"[concluder] finish={choice.finish_reason} content={len(text)} thinking={len(thinking)}")

        if not text:
            raise RuntimeError(
                f"Concluder returned nothing (finish={choice.finish_reason}, thinking={len(thinking)} chars)"
            )
        return text