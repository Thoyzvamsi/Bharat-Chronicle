import hashlib
import json
import logging
import os
import re
import threading
from pathlib import Path
from urllib.parse import quote
 
import httpx
import trafilatura
from dotenv import load_dotenv
 
try:
    import pymupdf  # only needed for PDF pages
except ImportError:
    try:
        import fitz as pymupdf  # older pymupdf installs
    except ImportError:
        pymupdf = None
 
from src.models import Source
 
load_dotenv()
log = logging.getLogger(__name__)
 
TAVILY_KEY = os.getenv("TAVILY_API_KEY")
HEADERS = {"User-Agent": "Bharat-Chronicle/1.0.0 (research project; thoyzvamsi@gmail.com)"}
CACHE = Path("cache")
CACHE.mkdir(exist_ok=True)
MAX_BYTES = 30_000_000   # skip files bigger than this
 
STOP = {
    "the", "and", "from", "with", "for", "text", "that", "this", "was", "were",
    "what", "who", "how", "when", "where", "which", "why", "does", "did", "are",
    "has", "have", "had", "into", "about", "contested",
}
 
# ---------- small helpers ----------
 
def extract_json(text: str) -> dict:
    match = re.search(r"\{.*\}", text, re.DOTALL)
    if not match:
        raise ValueError("No JSON found in model output")
    return json.loads(match.group(0))
 
 
def keywords_of(text: str) -> list[str]:
    """Important words of a sentence, no duplicates, order kept."""
    words = [w for w in re.findall(r"\w+", text.lower()) if len(w) > 2 and w not in STOP]
    return list(dict.fromkeys(words))
 
 
def _cache_file(key: str, ext: str) -> Path:
    return CACHE / (hashlib.md5(key.encode()).hexdigest() + ext)


def _write(path: Path, text: str) -> None:
    """Write through a temp file, so another thread never reads a half-written file."""
    tmp = path.with_name(f"{path.name}.{threading.get_ident()}.tmp")
    tmp.write_text(text, encoding="utf-8")
    os.replace(tmp, path)


def _bare_site(site: str) -> str:
    """'https://www.example.org/' -> 'www.example.org'"""
    return re.sub(r"^https?://", "", site).strip("/")
 
 
# ---------- search: each returns a list of URLs, [] = no results, None = the call failed ----------
 
def search_archive(name: str, n: int = 3) -> list[str] | None:
    words = keywords_of(name)[:5]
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
    f = _cache_file(f"{source.site}|{source.name}|{source.query}|{n}", ".json")
    if f.exists():
        return json.loads(f.read_text())
 
    if "archive.org" in source.site:
        urls = search_archive(source.name, n)
    elif "wikisource" in source.site:
        urls = search_wikisource(source.name, n)
    else:
        urls = tavily_search(f"{source.query or source.name} site:{_bare_site(source.site)}", n)
 
    if urls is None:   # the call failed, so do not cache it and try again next time
        return []
    _write(f, json.dumps(urls))   # "no results" is cached too, so it never costs a Tavily credit twice
    return urls
 
 
# ---------- download: URL -> clean text ----------
 
def fetch_text(url: str) -> str | None:
    url = url.split("#")[0]   
    f = _cache_file(url, ".txt")
    dead = _cache_file(url, ".missing")
    if f.exists():
        return f.read_text(encoding="utf-8")
    if dead.exists():   # this link was 404/410 before, don't ask again
        return None
 
    try:
        r = httpx.get(url, timeout=30, follow_redirects=True, headers=HEADERS)
        r.raise_for_status()
    except httpx.HTTPStatusError as e:
        log.warning("fetch failed %s: %s", url, e)
        if e.response.status_code in (404, 410):
            _write(dead, url)
        return None
    except httpx.HTTPError as e:
        log.warning("fetch failed %s: %s", url, e)
        return None
    if len(r.content) > MAX_BYTES:
        _write(dead, url)
        return None
 
    ctype = r.headers.get("content-type", "").lower()
    if "pdf" in ctype:
        if pymupdf is None:
            return None
        with pymupdf.open(stream=r.content, filetype="pdf") as doc:
            text = "\n".join(page.get_text() for page in doc)
    elif "text/plain" in ctype:   # archive.org books come as plain text
        text = r.text
    else:                         # normal web page
        text = trafilatura.extract(r.text) or ""
 
    if len(text) < 500:           # blocked, empty or login page
        return None
    _write(f, text)
    _write(f.with_suffix(".url"), url)
    return text
 
 
# ---------- cut and pick ----------
 
def chunk(text: str, size: int = 600, overlap: int = 100) -> list[str]:
    words = text.split()
    step = size - overlap
    return [" ".join(words[i:i + size]) for i in range(0, len(words), step)]
 
 
def best_pieces(chunks: list[str], keywords: list[str], k: int = 3) -> list[str]:
    """Top k pieces by how many different keywords they contain.
    A piece needs at least 2 different keywords, so unrelated pages give []."""
    need = min(2, len(keywords))
    scored = []
    for c in chunks:
        low = c.lower()
        counts = [low.count(w) for w in keywords]
        distinct = sum(1 for n in counts if n)
        if distinct >= need:
            scored.append((distinct, sum(counts), c))
    scored.sort(key=lambda x: (x[0], x[1]), reverse=True)
    return [c for _, _, c in scored[:k]]