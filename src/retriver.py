from src.models import Question, Resource, Retrieved
from src.utils import best_pieces, chunk, fetch_text, keywords_of, search
 
def retrieve(question: Question, pieces_per_page: int = 3) -> Retrieved:
    """For one question: search each source, download the pages,
    keep only the pieces that match the question."""
    keywords = keywords_of(question.question)
    resources: list[Resource] = []
    not_found: list[str] = []
    seen: set[str] = set()
 
    for source in question.sources:
        got_something = False
        for url in search(source):
            if url in seen:
                continue
            seen.add(url)
 
            text = fetch_text(url)
            if not text:
                continue
            pieces = best_pieces(chunk(text), keywords, pieces_per_page)
            if pieces:   # pages with nothing about the question are dropped
                resources.append(Resource(source_name=source.name, url=url, pieces=pieces))
                got_something = True
 
        if not got_something:
            not_found.append(source.name)
 
    return Retrieved(
        question_id=question.id,
        question=question.question,
        resources=resources,
        not_found=not_found,
    )