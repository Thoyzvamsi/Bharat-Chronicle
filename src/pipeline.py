import os,time
from dotenv import load_dotenv
from sarvamai import SarvamAI
from src.retriever import retrieve
from src.agents.questioner import QuestionerAgent
from src.agents.reader import ReaderAgent
from src.agents.concluder import ConcluderAgent
from src.examples import format_for_reader, make_context

MAX_ITER = 1    # Change Iters with your requirement

load_dotenv()
api_key = os.getenv("SARVAM_API_KEY")

questioner_model = "glm5.3-flash"
reader_model = "deepseekv4.1-flash-1017"
concluder_model = "sarvam-105b"

client = SarvamAI(api_subscription_key=api_key ,timeout=300)
reader_response = None

questioner_agent = QuestionerAgent(
    client=client,
    questioner_model=questioner_model,
    max_tokens=3000,
)

reader_agent = ReaderAgent(
    client=client,
    reader_model=reader_model,
    max_tokens=12000,
)

concluder_agent = ConcluderAgent(
    client=client,
    concluder_model=concluder_model,
    max_tokens=15000,
)

def processing_stream(theory: str):
    information_found, asked, ready = [], [], False
    context, notes = None, ""
    try:
        for i in range(MAX_ITER):
            yield {"stage": "questioning", "round": i + 1}
            q = questioner_agent.questioner(theory=theory, pre_context=context)
            if q.ready:
                ready = True
                break

            yield {"stage": "questions", "round": i + 1,
                   "items": [x.question for x in q.questions]}

            new_found = 0
            for qq in q.questions:
                asked.append(qq.question)
                yield {"stage": "retrieving", "question": qq.question}
                r = retrieve(qq)
                new_found += len(r.resources)
                print(f"[retrieve] {len(r.resources)} sources, not found: {r.not_found}")
                information_found.append((qq, r))

            if new_found == 0:
                if not any(r.resources for _, r in information_found):
                    raise RuntimeError("No sources could be downloaded. Check TAVILY_API_KEY and internet.")
                break   # nothing new this round, so another round won't help

            yield {"stage": "reading"}
            notes = reader_agent.reader(
                theory=theory,
                information_found=format_for_reader(information_found),
            )
            print(f"[reader] notes={len(notes)} chars")
            context = make_context(q.claims, asked, notes)

            time.sleep(0.5)

        yield {"stage": "concluding"}
        conclusion = concluder_agent.conclusion(theory=theory, resource=notes)
        yield {"stage": "done", "answer": [{
            "id": "",
            "title": "Conclusion" if ready else "Conclusion (partial)",
            "content": conclusion,
        }]}
    except Exception as e:
        yield {"stage": "error", "message": str(e)}