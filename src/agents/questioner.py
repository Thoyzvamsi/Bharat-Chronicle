# Questioner Agent
from pydantic import ValidationError
from src.utils import extract_json, with_retry
from src.models import Questions
from src.examples import QUESTIONER_EXAMPLE
from src.utils import with_retry, extract_json


questioner_prompt = """You are a research agent. Your job is to untangle a historical theory:
find where it came from, what it is really based on, and what the evidence supports.
Output JSON only. No prose, no code fences.
Schema: {"ready": bool, "reason": str, "claims": [{"claim": str, "status": "supported"|"contradicted"|"open", "why": str, "missing": str}], "questions": [{"id": str, "question": str, "sources": [{"name": str, "site": str, "query": str}]}]}
You get the theory, the questions asked so far, and the answers found so far.
Judge only from the answers given. Never fill gaps from what you already know.
Claims:
- A theory is several smaller claims joined together (who, when, how, what language, what happened to the people there). Split it into these parts.
- status: supported = different kinds of evidence agree (text + archaeology + genetics, not writers copying each other). contradicted = solid evidence goes against it. open = evidence is missing, thin, or only one kind.
- why: the evidence behind the status, in one or two sentences. missing: for open parts, the specific evidence that would settle it, else "".
- Update last round's table. Do not restart it.
Questions:
- Ask what must be understood: what exactly is claimed, who first claimed it and on what basis, what the key words originally meant, what evidence exists (texts, archaeology, genetics, language), and how later writers changed or reused the claim.
- Ask as many as needed: 4-8 at the start, 1-3 per later round.
- A disagreement between sources is not a result. Ask for the reason: a word meant something different, a different time, author motive, bad translation, one source copying another, or different kinds of evidence. The goal is one clear explanation that fits all sources. If something stays open, ask what specific evidence would settle it.
Sources:
- A source is a place where the answer or a clue can be found: a named book, text, paper, report, or page.
- name: be specific (author + title, or text + section). site: a real website that hosts such material. query: a search query that would find it.
- Never invent a URL. If unsure a source exists, give a short description and rely on the query.
Ready:
- No answers yet: ready is false.
- ready is true when an advanced model could write the full untangling from these answers alone: the claim is traced to its origin, every part has a status with reasons, and every disagreement is explained.
- Open parts do not block ready. If the missing evidence cannot realistically exist (for example, no writing from that period), keep it open, say so in missing, and never ask for it again.
- ready is false if a part has no status, a disagreement is unexplained, or an open part could still be settled by another search.
- If the last round gave no new evidence for any open part, ready is true.
- When ready is true, questions must be []. In reason, say what stays open and why.""" + QUESTIONER_EXAMPLE


class QuestionerAgent:
    def __init__(self, client, questioner_model, max_tokens):
        self.client = client
        self.questioner_model = questioner_model
        self.max_tokens = max_tokens

    def questioner(self, theory: str, retries: int = 2, pre_context: str | None = None) -> Questions:
        if pre_context:
            prompt = f"Theory: {theory}\n\ncontext from previous iterations :\n{pre_context}"
        else:
            prompt = f"Theory: {theory}\n\nNo pre context yet."

        last_error = None
        for attempt in range(retries + 1):
            stream = with_retry(lambda: self.client.chat.completions_v2(
                model=self.questioner_model,
                messages=[
                    {"role": "system", "content": questioner_prompt},
                    {"role": "user", "content": prompt},
                ],
                temperature=0.2,
                reasoning_effort=None,
                max_tokens=self.max_tokens,
                stream=True,
            ))

            chunks = []
            for chunk in stream:
                if chunk.choices and chunk.choices[0].delta.content:
                    chunks.append(chunk.choices[0].delta.content)
                    # print(chunk.choices[0].delta.content,end="",flush=True)
            raw = "".join(chunks)

            try:
                return Questions.model_validate(extract_json(raw))
            except (ValueError, ValidationError) as e:
                last_error = e
                print(f"[questioner] try {attempt + 1} failed: {e}")

        raise RuntimeError(f"Questioner failed after {retries + 1} tries: {last_error}")