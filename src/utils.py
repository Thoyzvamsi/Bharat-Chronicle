import hashlib,threading,logging
import json,os,re
from pathlib import Path
import httpx
import trafilatura
import random,time
 
try:
    import pymupdf  # only needed for PDF pages
except ImportError:
    try:
        import fitz as pymupdf  # older pymupdf installs
    except ImportError:
        pymupdf = None
# skip files bigger than this
 
log = logging.getLogger(__name__)
 
# ---------- small helpers ----------
 
def extract_json(text: str) -> dict:
    match = re.search(r"\{.*\}", text, re.DOTALL)
    if not match:
        raise ValueError(f"No JSON found in model output: {text[:200]!r}")
    raw = match.group(0)
    raw = re.sub(r'"id":\s*"id":', '"id":', raw)  # model glitch: "id": "id": "3"
    try:
        return json.loads(raw)
    except json.JSONDecodeError as e:
        print(f"[bad json] near: {raw[max(0, e.pos - 80): e.pos + 80]!r}")
        try:
            from json_repair import repair_json
        except ImportError:
            raise e
        return json.loads(repair_json(raw))
 
 
def keywords_of(text: str ,STOP: set[str]) -> list[str]:
    """Important words of a sentence, no duplicates, order kept."""
    words = [w for w in re.findall(r"\w+", text.lower()) if len(w) > 2 and w not in STOP]
    return list(dict.fromkeys(words))
 
 
def _cache_file(key: str, ext: str, cache: Path) -> Path:
    return cache / (hashlib.md5(key.encode()).hexdigest() + ext)


def _write(path: Path, text: str) -> None:
    """Write through a temp file, so another thread never reads a half-written file."""
    tmp = path.with_name(f"{path.name}.{threading.get_ident()}.tmp")
    tmp.write_text(text, encoding="utf-8")
    os.replace(tmp, path)


def _bare_site(site: str) -> str:
    """'https://www.example.org/' -> 'www.example.org'"""
    return re.sub(r"^https?://", "", site).strip("/")

def with_retry(fn, tries=2):
    for i in range(tries):
        t = time.time()
        try:
            out = fn()
            print(f"call took {time.time() - t:.0f}s")
            return out
        except (httpx.TimeoutException, httpx.NetworkError):
            if i == tries - 1:
                raise
        except Exception as e:
            if "429" not in str(e) or i == tries - 1:
                raise
        time.sleep(2 ** i + random.random())
 
# ---------- download: URL -> clean text ----------
 
def fetch_text(url: str, HEADERS: dict[str, str], MAX_BYTES, cache: Path) -> str | None:
    url = url.split("#")[0]   
    f = _cache_file(url, ".txt", cache)
    dead = _cache_file(url, ".missing", cache)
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

def as_text(h):
    return "\n\n".join(f"Q: {q}\nA: {a}" for q, a in h)