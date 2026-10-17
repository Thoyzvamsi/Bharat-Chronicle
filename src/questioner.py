# Questioner Agent
from pydantic import ValidationError
from src.utils import extract_json
from src.models import Questions

class QuestionerAgent:
    def __init__(self, client, questioner_model, questioner_prompt):
        self.client = client
        self.questioner_model = questioner_model
        self.questioner_prompt = questioner_prompt

    def questioner(self, theory: str, retries: int = 2, pre_context: str | None = None) -> Questions:
        if pre_context:
            prompt = (f"Theory: {theory}\n\n"
                      f"context from previous iterations :\n{pre_context}")
        else:
            prompt = f"Theory: {theory}\n\nNo pre context yet."

        last_error = None
        for _ in range(retries + 1):
            response = self.client.chat.completions(   # Sarvam SDK: a plain call, not .create
                model=self.questioner_model,
                messages=[
                    {"role": "system", "content": self.questioner_prompt},
                    {"role": "user", "content": prompt},
                ],
                temperature=0.2,
                reasoning_effort=None,
                max_tokens=4000,
            )
            json_text = response.choices[0].message.content or ""

            try:
                return Questions.model_validate(extract_json(json_text))
            except (ValueError, ValidationError) as e:
                last_error = e
        raise RuntimeError(f"Questioner failed: {last_error}")