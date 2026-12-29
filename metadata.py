import html, json, textwrap
from urllib.parse import quote, urlsplit

PLACEHOLDER_URL = "https://dossierlfi.github.io"
SITE_URL = PLACEHOLDER_URL
SITE_NAME = "Dossier LFI"
SITE_TAGLINE = "Les faits et les citations, sourcés (revue de presse)"
DESCRIPTION_LENGTH = 160
NOINDEX = '<meta name="robots" content="noindex">'

def absolute_url(path):
    return f"{SITE_URL}/{quote(path)}"

def summarize(text):
    return textwrap.shorten(text, DESCRIPTION_LENGTH, placeholder="…")

def source_domain(url):
    return urlsplit(url).netloc.removeprefix("www.")

def sources_summary(links):
    domains = dict.fromkeys(map(source_domain, links))
    return f"Sources : {', '.join(domains)}" if domains else ""

def article_description(article):
    return summarize(article["description"] or sources_summary(article.get("links", [])) or article["title"])

def meta_tag(attribute, name, content):
    return f'<meta {attribute}="{name}" content="{html.escape(content)}">'

def page_metadata(title, description, path, kind="website", image=None):
    url = absolute_url(path)
    tags = [
        meta_tag("name", "description", description),
        f'<link rel="canonical" href="{html.escape(url)}">',
        meta_tag("property", "og:type", kind),
        meta_tag("property", "og:site_name", SITE_NAME),
        meta_tag("property", "og:locale", "fr_FR"),
        meta_tag("property", "og:title", title),
        meta_tag("property", "og:description", description),
        meta_tag("property", "og:url", url),
        meta_tag("name", "twitter:card", "summary_large_image" if image else "summary"),
    ]
    if image:
        tags.append(meta_tag("property", "og:image", absolute_url(image)))
    return "\n".join(tags)

def article_metadata(article, path):
    image = next(iter(article.get("images", [])), None)
    tags = page_metadata(article["title"], article_description(article), path, "article", image)
    return f"{tags}\n{structured_data(article, path)}"

def structured_data(article, path):
    data = {
        "@context": "https://schema.org",
        "@type": "Article",
        "headline": article["title"],
        "description": article_description(article),
        "url": absolute_url(path),
        "inLanguage": "fr",
        "image": [absolute_url(image) for image in article.get("images", [])],
        "citation": article.get("links", []),
    }
    content = json.dumps(data, ensure_ascii=False).replace("<", "\\u003c")
    return f'<script type="application/ld+json">{content}</script>'

def sitemap(paths):
    entries = "\n".join(f"<url><loc>{html.escape(absolute_url(path))}</loc></url>" for path in paths)
    return f"""<?xml version="1.0" encoding="UTF-8"?>
<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
{entries}
</urlset>
"""

def robots():
    return f"User-agent: *\nAllow: /\n\nSitemap: {absolute_url('sitemap.xml')}\n"
