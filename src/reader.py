class ReaderAgent:
    def __init__(self,client, reader_model, reader_prompt):
        self.client = client
        self.reader_model = reader_model
        self.reader_prompt = reader_prompt

    def reader(self, theory: str, question: str, retriever_response) -> str:
        prompt = (f"Theory: {theory}\n\n"
                f"Question: {question}\n\n"
                f"Resources:\n{retriever_response}")

        response = self.client.chat.completions_v2(
            model=self.reader_model,
            messages=[
                {"role": "system", "content": self.reader_prompt},
                {"role": "user", "content": prompt},
            ],
            reasoning_effort="low",
            max_tokens=12000,
        )
        return response.choices[0].message.content or ""