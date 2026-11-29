import httpx,os,logging,json
from src import utils
from src.models import Source
from dotenv import load_dotenv
from urllib.parse import quote
from src.models import Question, Resource, Retrieved
from pathlib import Path

load_dotenv()
TAVILY_KEY = os.getenv("TAVILY_API_KEY")
 
HEADERS = {"User-Agent": "Bharat-Chronicle/1.0.0 (research project; thoyzvamsi@gmail.com)"}
CACHE = Path("cache")
CACHE.mkdir(exist_ok=True)
MAX_BYTES = 30_000_000   
log = logging.getLogger(__name__)
STOP = {
    "the", "and", "from", "with", "for", "text", "that", "this", "was", "were",
    "what", "who", "how", "when", "where", "which", "why", "does", "did", "are",
    "has", "have", "had", "into", "about", "contested",
}

def retrieve(question: Question, pieces_per_page: int = 3) -> Retrieved:
    """For one question: search each source, download the pages,
    keep only the pieces that match the question."""
    keywords = utils.keywords_of(text=question.question,STOP=STOP)
    resources: list[Resource] = []
    not_found: list[str] = []
    seen: set[str] = set()
 
    for source in question.sources:
        got_something = False
        for url in search(source):
            if url in seen:
                continue
            seen.add(url)

            try:
                text = utils.fetch_text(url, HEADERS=HEADERS, MAX_BYTES=MAX_BYTES, cache=CACHE)
            except Exception as e:
                log.warning("skip %s: %s", url, e)
                continue
            if not text:          # keep this line: fetch_text returns None for dead or empty pages
                continue

            pieces = utils.best_pieces(utils.chunk(text), keywords, pieces_per_page)
            if pieces:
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

# ---------- search: each returns a list of URLs, [] = no results, None = the call failed ----------
 
def search_archive(name: str, n: int = 3) -> list[str] | None:

    words = utils.keywords_of(text=name,STOP=STOP)[:5]
    if not words:
        return []
 
    def run(query: str) -> list[dict]:
        r = httpx.get(
            "https://archive.org/advancedsearch.php", timeout=20, headers=HEADERS,
            params={"q": f"{query} AND mediatype:texts", "fl[]": "identifier",
                    "sort[]": "downloads desc", "rows": n, "output": "json"},
        )
        r.raise_for_status()
        return r.json()["response"]["docs"]
 
    try:
        docs = run("title:(" + " AND ".join(words) + ")")
        if not docs:  # the words may be in the author or description, not the title
            docs = run("(" + " AND ".join(words) + ")")
    except (httpx.HTTPError, KeyError, ValueError):
        return None
    return [f"https://archive.org/download/{d['identifier']}/{d['identifier']}_djvu.txt"
            for d in docs]
 
 
def search_wikisource(name: str, n: int = 3) -> list[str] | None:
    try:
        r = httpx.get(
            "https://en.wikisource.org/w/api.php", timeout=20, headers=HEADERS,
            params={"action": "query", "list": "search", "srsearch": name,
                    "srlimit": n, "format": "json"},
        )
        r.raise_for_status()
        hits = r.json()["query"]["search"]
    except (httpx.HTTPError, KeyError, ValueError):
        return None
    return [f"https://en.wikisource.org/wiki/{quote(h['title'].replace(' ', '_'))}"
            for h in hits]
 
 
def tavily_search(q: str, n: int = 3) -> list[str] | None:
    if not TAVILY_KEY:
        log.warning("TAVILY_API_KEY is missing, skipping general search")
        return None
    try:
        r = httpx.post(
            "https://api.tavily.com/search", timeout=20,
            headers={"Authorization": f"Bearer {TAVILY_KEY}"},
            json={"query": q, "max_results": n},
        )
        r.raise_for_status()
        return [x["url"] for x in r.json()["results"]]
    except (httpx.HTTPError, KeyError, ValueError):
        return None
 
 
def search(source: Source, n: int = 3) -> list[str]:
    """Pick the right search for the site. Results are cached so repeat runs cost nothing."""
    
    BLOCKED = ("jstor.org", "nature.com", "oxfordhandbooks.com", "sciencedirect.com", "academia.edu")
    f = utils._cache_file(f"{source.site}|{source.name}|{source.query}|{n}", ".json", cache=CACHE)
    if f.exists():
        return json.loads(f.read_text())
 
    if "archive.org" in source.site:
        urls = search_archive(source.name, n)
    elif "wikisource" in source.site:
        urls = search_wikisource(source.name, n)
    else:
        site = utils._bare_site(source.site)
        q = source.query or source.name
        if not any(b in site for b in BLOCKED):
            q += f" site:{site}"   # blocked sites: search the open web instead
        urls = tavily_search(q, n)
 
    if urls is None:   # the call failed, so do not cache it and try again next time
        return []
    utils._write(f, json.dumps(urls))   # "no results" is cached too, so it never costs a Tavily credit twice
    return urls