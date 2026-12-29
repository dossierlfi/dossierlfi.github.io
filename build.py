#!/usr/bin/env python3
"""Generate static site in docs/ from articles/*.md (Python 3.11+)."""
import shutil, sys
from collections import Counter

import metadata
import pages
from article_loader import IMAGES, ROOT, load_articles
from thumbnails import thumbnail_path, write_thumbnail

DIST = ROOT / "docs"
STATIC = ROOT / "static"
IGNORED_FILES = shutil.ignore_patterns(".DS_Store")

def write(relative_path, content):
    target = DIST / relative_path
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(content, encoding="utf-8")

def reset_dist():
    shutil.rmtree(DIST, ignore_errors=True)
    shutil.copytree(STATIC, DIST, ignore=IGNORED_FILES)
    shutil.copytree(IMAGES, DIST / "images", ignore=IGNORED_FILES)

def write_thumbnails(articles):
    for image in {article["images"][0] for article in articles if article["images"]}:
        write_thumbnail(ROOT / image, DIST / thumbnail_path(image))

def write_pages(articles, tag_counts):
    write("index.html", pages.home_page(articles, tag_counts))
    write("404.html", pages.not_found_page(articles, tag_counts))
    for tag in tag_counts:
        write(f"{pages.tag_path(tag)}index.html", pages.tag_page(tag, articles, tag_counts))
    for article in articles:
        write(f"{pages.article_path(article)}index.html", pages.article_page(article, articles, tag_counts))

def write_crawler_files(articles, tag_counts):
    paths = ["", *map(pages.article_path, articles), *map(pages.tag_path, pages.recurring_tags(tag_counts))]
    write("sitemap.xml", metadata.sitemap(paths))
    write("robots.txt", metadata.robots())

def warn_about_placeholder_url():
    if metadata.SITE_URL == metadata.PLACEHOLDER_URL:
        print("Warning: set SITE_URL in metadata.py before publishing", file=sys.stderr)

def main():
    articles = load_articles()
    tag_counts = Counter(tag for article in articles for tag in article["tags"])
    reset_dist()
    write_thumbnails(articles)
    write_pages(articles, tag_counts)
    write_crawler_files(articles, tag_counts)
    warn_about_placeholder_url()
    print(f"{len(articles)} articles, {len(tag_counts)} tags -> {DIST.name}/")

if __name__ == "__main__":
    main()
