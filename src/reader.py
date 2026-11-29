from src.examples import READER_PROMPT as reader_prompt
from src.utils import with_retry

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
        return response.choices[0].message.content or ""