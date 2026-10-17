from pydantic import BaseModel, field_validator

class Source(BaseModel):
    name: str          # specific book or text, e.g. "Rigveda Griffith"
    site: str          # where it is online, e.g. "archive.org"
    query: str = ""    # web search query (used for general sites)

class Claim(BaseModel):
    claim: str
    status: str
    why: str
    missing: str

class Question(BaseModel):
    id: str = ""       # our code sets the real id, so the model's id is not trusted
    question: str
    sources: list[Source]

    @field_validator("id", mode="before")
    @classmethod
    def _id_to_text(cls, v):
        return str(v)  # models often write 1 instead of "1"


class Questions(BaseModel):
    ready: bool
    claims: list[Claim]
    reason: str = ""
    questions: list[Question] = []


class Resource(BaseModel):
    source_name: str     # which planner source this came from
    url: str             # page we downloaded
    pieces: list[str]    # the parts of the page that best match the question


class Retrieved(BaseModel):
    question_id: str
    question: str
    resources: list[Resource]
    not_found: list[str] = []   # source names we could not get. NOT evidence either way.
