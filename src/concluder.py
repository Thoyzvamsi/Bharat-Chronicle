class ConcluderAgent:
    def __init__(self,client, concluder_model, concluder_prompt):
        self.client = client
        self.concluder_model = concluder_model
        self.concluder_prompt = concluder_prompt

    def conclusion(self,theory: str, resource: str) -> str:
        prompt = f"""Theory : {theory},
        information and facts collected through the previous iterations :{resource}"""

        response = self.client.chat.completions(
            model = self.concluder_model,
            messages = [
                {'role':'system','content':self.concluder_prompt},
                {'role':'user','content':prompt},
            ],
            reasoning_effort = 'high',
            max_tokens = 10000
        )

        return response.choices[0].message.content or ""