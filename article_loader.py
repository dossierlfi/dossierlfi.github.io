import datetime, html, re, sys, unicodedata
from pathlib import Path
from urllib.parse import unquote, urlsplit

from markdown import markdown

ROOT = Path(__file__).resolve().parent
ARTICLES = ROOT / "articles"
IMAGES = ROOT / "images"
SLUG_PATTERN = re.compile(r"[a-z0-9]+(-[a-z0-9]+)*")
ARTICLE_PATTERN = re.compile(
    r"\s*# (?P<title>[^\n]+)\n\s*"
    r"[-*] Date\s*:[^\S\n]*(?P<date>[^\n]*)\n\s*"
    r"[-*] Tags\s*:[^\S\n]*(?P<tags>[^\n]*)"
    r"(?P<content>(?:\n.*)?)", re.DOTALL)
SOURCES_HEADING = re.compile(r"^## Sources[^\S\n]*$", re.MULTILINE)
SOURCE_PATTERN = re.compile(r"[-*]\s+<?(https?://[^\s<>]+)>?")
IMAGE_PATTERN = re.compile(r'<img alt="(?P<alt>[^"]*)" src="(?P<source>[^"]*)"[^>]*>')
HTML_TAG_PATTERN = re.compile(r"<[^>]+>")
FORBIDDEN_TAG_CHARS = set("+/\\?#%|")

def fail(message):
    sys.exit(f"Error: {message}")

def load_articles():
    articles = [read_article(path) for path in sorted(ARTICLES.glob("*.md"))]
    if not articles:
        fail(f"no .md file found in {ARTICLES.name}/")
    return sorted(articles, key=lambda article: article["date"], reverse=True)

def read_article(path):
    check_slug(path)
    match = ARTICLE_PATTERN.fullmatch(path.read_text(encoding="utf-8"))
    if not match:
        fail(f"{path.name}: must start with '# Title', then '- Date : YYYY-MM-DD' and '- Tags : a, b'")
    body, sources = split_sources(match["content"])
    body_html = markdown(body)
    return {
        "slug": path.stem,
        "title": match["title"].strip(),
        "date": parse_date(path, match["date"].strip()),
        "tags": parse_tags(path, match["tags"]),
        "links": parse_sources(path, sources),
        "images": parse_images(path, body_html),
        "description": plain_text(body_html),
        "body_html": body_html,
    }

def check_slug(path):
    if not SLUG_PATTERN.fullmatch(path.stem):
        fail(f"{path.name}: file name must use lowercase without accents, digits, hyphens")

def split_sources(content):
    body, *sources = SOURCES_HEADING.split(content, maxsplit=1)
    return body, "".join(sources)

def parse_date(path, text):
    try:
        return datetime.date.fromisoformat(text)
    except ValueError:
        fail(f"{path.name}: invalid date {text!r}, expected YYYY-MM-DD")

def parse_tags(path, text):
    tags = {unicodedata.normalize("NFC", tag.strip().lower()) for tag in text.split(",") if tag.strip()}
    for tag in tags:
        if tag in (".", "..") or FORBIDDEN_TAG_CHARS & set(tag):
            fail(f"{path.name}: invalid tag {tag!r}")
    return sorted(tags)

def parse_sources(path, text):
    return [parse_source(path, line.strip()) for line in text.splitlines() if line.strip()]

def parse_source(path, line):
    match = SOURCE_PATTERN.fullmatch(line)
    if not match or not urlsplit(match[1]).netloc:
        fail(f"{path.name}: invalid source {line!r}, expected '- <https://...>'")
    return match[1]

def image_path(source):
    return unquote(html.unescape(source)).removeprefix("../")

def parse_images(path, body_html):
    sources = [match["source"] for match in IMAGE_PATTERN.finditer(body_html)]
    for source in sources:
        if not source.startswith("../images/") or not is_site_image(image_path(source)):
            fail(f"{path.name}: image must be an existing file written as ../images/name: {source}")
    return [image_path(source) for source in sources]

def is_site_image(image):
    resolved = (ROOT / image).resolve()
    return resolved.is_relative_to(IMAGES) and resolved.is_file()

def plain_text(body_html):
    return html.unescape(HTML_TAG_PATTERN.sub("", body_html)).strip()
