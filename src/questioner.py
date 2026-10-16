# Planner Agent
from pydantic import BaseModel ,ValidationError
from src.utils import extract_json

class Source(BaseModel):
    name: str    # specific book, text, paper, or page
    site: str    # where it is online, e.g. archive.org, wikisource.org
    query: str   # web search query that finds it

class Question(BaseModel):
    id: str
    question: str
    sources: list[Source]

class Plan(BaseModel):
    ready: bool
    reason: str
    questions: list[Question] = []

class QuestionerAgent:
    def __init__(self,client ,questioner_model ,questioner_prompt):
        self.client = client
        self.questioner_model = questioner_model
        self.questioner_prompt = questioner_prompt

    def questioner(self ,theory: str ,retries: int = 2 ,pre_context: str = None) -> Plan:
        last_error = None
        if pre_context:
            prompt = f"Theory: {theory} and Pre Context: {pre_context}"
        prompt = f"Theory: {theory} and no pre context"

        for _ in range(retries+1):
            response = self.client.chat.completions(
                model = self.questioner_model,
                messages = [
                    {"role" : "system" ,"content" : self.questioner_prompt},
                    {"role" : "user" ,"content": prompt}
                ],
                temperature = 0.2,
                reasoning_effort = None,
                max_tokens = 4000,
            )
            json_text = response.choices[0].message.content

            try:
                return Plan.model_validate(extract_json(json_text))
            except (ValueError, ValidationError) as e:
                last_error = e
        raise RuntimeError(f"Planner Failed error : {last_error}")