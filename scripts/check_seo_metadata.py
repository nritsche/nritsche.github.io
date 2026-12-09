"""Validate SEO metadata in the generated GitHub Pages HTML."""

from html.parser import HTMLParser
from pathlib import Path


class PageMetadata(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.titles = []
        self.descriptions = []
        self.og_titles = []
        self.og_descriptions = []
        self.in_title = False

    def handle_starttag(self, tag, attrs):
        attributes = dict(attrs)
        if tag == "title":
            self.in_title = True
            self.titles.append("")
        elif tag == "meta":
            if attributes.get("name") == "description":
                self.descriptions.append(attributes.get("content", ""))
            elif attributes.get("property") == "og:title":
                self.og_titles.append(attributes.get("content", ""))
            elif attributes.get("property") == "og:description":
                self.og_descriptions.append(attributes.get("content", ""))

    def handle_data(self, data):
        if self.in_title:
            self.titles[-1] += data

    def handle_endtag(self, tag):
        if tag == "title":
            self.in_title = False


for filename in ("index.html", "contributions.html"):
    parser = PageMetadata()
    parser.feed((Path("site") / filename).read_text(encoding="utf-8"))
    assert len(parser.titles) == 1, f"{filename}: expected one title"
    assert len(parser.descriptions) == 1, f"{filename}: expected one meta description"
    title, description = parser.titles[0].strip(), parser.descriptions[0].strip()
    assert 0 < len(title) <= 60, f"{filename}: title length {len(title)}"
    assert 70 <= len(description) <= 160, (
        f"{filename}: description length {len(description)}"
    )
    if filename == "index.html":
        assert 50 <= len(title) <= 60, f"{filename}: homepage title length {len(title)}"
        assert parser.og_titles == [title], f"{filename}: Open Graph title mismatch"
        assert parser.og_descriptions == [description], (
            f"{filename}: Open Graph description mismatch"
        )
    print(f"{filename}: title {len(title)} chars; description {len(description)} chars")
