import html, re
from itertools import groupby
from string import Template
from urllib.parse import quote

import metadata
import thumbnails
from article_loader import IMAGE_PATTERN, ROOT, image_path

TEMPLATES = ROOT / "templates"
NEW_TAB = 'target="_blank" rel="noopener"'
HOME_TITLE = f"{metadata.SITE_NAME} – {metadata.SITE_TAGLINE}"
HOME_DESCRIPTION = "Les faits et les citations sur La France insoumise (LFI) : déclarations, votes, condamnations et sondages, datés et sourcés."
MONTHS = ("janvier", "février", "mars", "avril", "mai", "juin", "juillet", "août", "septembre", "octobre", "novembre", "décembre")

def render(template, **values):
    return Template((TEMPLATES / template).read_text(encoding="utf-8")).substitute(values)

def article_path(article):
    return f"a/{article['slug']}/"

def tag_path(tag):
    return f"tag/{tag}/"

def recurring_tags(tag_counts):
    return [tag for tag, count in sorted(tag_counts.items(), key=lambda item: (-item[1], item[0])) if count > 1]

def keep_punctuation_attached(text):
    return re.sub(r" (?=[»;:!?%€])", "\u00a0", text.replace("« ", "«\u00a0"))

def highlighted_title(article):
    title = keep_punctuation_attached(html.escape(article["title"]))
    return re.sub(r"«[^»]*»", r"<mark>\g<0></mark>", title)

def day_and_month(date):
    return f"{'1er' if date.day == 1 else date.day} {MONTHS[date.month - 1]}"

def date_element(date, label):
    return f'<time datetime="{date.isoformat()}">{label}</time>'

def tag_links(article):
    return "".join(f'<a href="/{quote(tag_path(tag))}">#{html.escape(tag)}</a>' for tag in article["tags"])

def source_list(article):
    entries = "".join(
        f'<li><a href="{html.escape(url)}" {NEW_TAB}>{html.escape(metadata.source_domain(url))}</a></li>'
        for url in article["links"])
    return f'<ul class="sources">{entries}</ul>'

def thumbnail(article):
    if not article["images"]:
        return ""
    url = quote(thumbnails.thumbnail_path(article["images"][0]))
    width, height = thumbnails.SIZE
    return (f'<a class="thumbnail" href="/{article_path(article)}" tabindex="-1" aria-hidden="true">'
            f'<img src="/{url}" alt="" width="{width}" height="{height}" loading="lazy"></a>')

def entry(article):
    return render(
        "entry.html",
        date=date_element(article["date"], day_and_month(article["date"])),
        url=f"/{article_path(article)}",
        title=highlighted_title(article),
        sources=source_list(article),
        tags=tag_links(article),
        thumbnail=thumbnail(article))

def entries_by_year(articles):
    return "\n".join(
        f"<h2>{year}</h2>\n" + "\n".join(map(entry, group))
        for year, group in groupby(articles, key=lambda article: article["date"].year))

def navigation_link(path, label, count, current_path):
    current = ' aria-current="page"' if path == current_path else ""
    return f'<a href="/{quote(path)}"{current}>{html.escape(label)} <span>{count}</span></a>'

def navigation(articles, tag_counts, current_path):
    links = [navigation_link("", "Tous les articles", len(articles), current_path)]
    links += [navigation_link(tag_path(tag), tag, tag_counts[tag], current_path) for tag in recurring_tags(tag_counts)]
    return "\n".join(links)

def page(title, head_metadata, site_navigation, content):
    return render("page.html", site_name=metadata.SITE_NAME, site_tagline=metadata.SITE_TAGLINE, title=html.escape(title), metadata=head_metadata, navigation=site_navigation, content=content)

def listing(heading, articles):
    return f"<h1>{html.escape(heading)}</h1>\n{entries_by_year(articles)}"

def home_page(articles, tag_counts):
    head_metadata = metadata.page_metadata(HOME_TITLE, HOME_DESCRIPTION, "")
    return page(HOME_TITLE, head_metadata, navigation(articles, tag_counts, ""), listing("Tous les articles", articles))

def not_found_page(articles, tag_counts):
    content = '<h1>Page introuvable</h1>\n<p>Cette adresse ne correspond à aucun article. <a href="/">Voir tous les articles</a></p>'
    return page(f"Page introuvable – {metadata.SITE_NAME}", metadata.NOINDEX, navigation(articles, tag_counts, None), content)

def tag_page(tag, articles, tag_counts):
    title = f"#{tag} – {metadata.SITE_NAME}"
    description = f"Les faits et les citations sur LFI liés au thème « {tag} », datés et sourcés."
    head_metadata = metadata.page_metadata(title, description, tag_path(tag))
    tagged = [article for article in articles if tag in article["tags"]]
    return page(title, head_metadata, navigation(articles, tag_counts, tag_path(tag)), listing(f"#{tag}", tagged))

def article_page(article, articles, tag_counts):
    content = render(
        "article.html",
        title=highlighted_title(article),
        date=date_element(article["date"], f"{day_and_month(article['date'])} {article['date'].year}"),
        body=article_body(article),
        sources=source_list(article),
        tags=tag_links(article))
    head_metadata = metadata.article_metadata(article, article_path(article))
    return page(f"{article['title']} – {metadata.SITE_NAME}", head_metadata, navigation(articles, tag_counts, None), content)

def article_body(article):
    return IMAGE_PATTERN.sub(lambda match: zoomable_image(article, match), keep_punctuation_attached(article["body_html"]))

def zoomable_image(article, match):
    url = f"/{quote(image_path(match['source']))}"
    alt = match["alt"] or html.escape(article["title"])
    return f'<a href="{url}" {NEW_TAB}><img src="{url}" alt="{alt}" loading="lazy"></a>'
