#!/usr/bin/env python3
"""doi-card: turn a DOI into a citation card.

Give it a DOI and it fetches the record from the public Crossref API and
prints a card you can paste into notes, a reading list, a manuscript, or the
description of a science video.

Usage
-----
    python3 doi_card.py 10.1016/j.ijbiomac.2024.129427
    python3 doi_card.py --short 10.1038/s41586-020-2649-2
    python3 doi_card.py --json 10.1038/s41586-020-2649-2
    python3 doi_card.py --out-dir cards 10.1016/j.ijbiomac.2024.129427

Standard library only, Python 3.8 or newer. No API key needed.
"""

import argparse
import html
import json
import os
import re
import sys
import urllib.error
import urllib.parse
import urllib.request

CROSSREF_WORKS = "https://api.crossref.org/works/"
USER_AGENT = "doi-card/1.0 (+https://github.com/chatgptbyreda-reda/doi-card)"
TAG_RE = re.compile(r"<[^>]+>")
WS_RE = re.compile(r"\s+")

LICENSE_NAMES = {
    "creativecommons.org/licenses/by/4.0": "CC BY 4.0",
    "creativecommons.org/licenses/by/3.0": "CC BY 3.0",
    "creativecommons.org/licenses/by-nc/4.0": "CC BY-NC 4.0",
    "creativecommons.org/licenses/by-nc-nd/4.0": "CC BY-NC-ND 4.0",
    "creativecommons.org/licenses/by-nc-sa/4.0": "CC BY-NC-SA 4.0",
    "creativecommons.org/licenses/by-sa/4.0": "CC BY-SA 4.0",
    "creativecommons.org/publicdomain/zero/1.0": "CC0 1.0",
    "elsevier.com/open-access/userlicense/1.0": "Elsevier open-access user licence",
}


def clean(text):
    """Strip JATS/HTML tags, unescape entities and collapse whitespace."""
    if not text:
        return ""
    return WS_RE.sub(" ", html.unescape(TAG_RE.sub(" ", text))).strip()


def fetch_work(doi, timeout=25):
    """Return the Crossref `message` object for one DOI."""
    url = CROSSREF_WORKS + urllib.parse.quote(doi.strip(), safe="/")
    request = urllib.request.Request(
        url, headers={"User-Agent": USER_AGENT, "Accept": "application/json"}
    )
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            return json.load(response)["message"]
    except urllib.error.HTTPError as exc:
        if exc.code == 404:
            raise LookupError("not registered with Crossref: %s" % doi)
        raise RuntimeError("Crossref answered HTTP %s for %s" % (exc.code, doi))
    except urllib.error.URLError as exc:
        raise RuntimeError("could not reach Crossref: %s" % exc.reason)


def year_of(work):
    for key in ("issued", "published-print", "published-online", "published", "created"):
        parts = (work.get(key) or {}).get("date-parts") or []
        if parts and parts[0] and parts[0][0]:
            return str(parts[0][0])
    return "n.d."


def authors_of(work):
    """List of (family, given) pairs. Organisations keep their whole name."""
    people = []
    for author in work.get("author") or []:
        family = (author.get("family") or "").strip()
        given = (author.get("given") or "").strip()
        if family:
            people.append((family, given))
        elif author.get("name"):
            people.append((author["name"].strip(), ""))
    return people


def initials(given):
    parts = [p for p in re.split(r"[\s\-]+", given) if p]
    return " ".join(p[0].upper() + "." for p in parts)


def apa_authors(people):
    if not people:
        return ""
    names = ["%s, %s" % (family, initials(given)) if given else family for family, given in people]
    if len(names) == 1:
        return names[0]
    if len(names) <= 20:
        return ", ".join(names[:-1]) + ", & " + names[-1]
    return ", ".join(names[:19]) + ", ... " + names[-1]


def vancouver_authors(people):
    names = []
    for family, given in people:
        compact = initials(given).replace(" ", "").replace(".", "")
        names.append((family + " " + compact).strip())
    if len(names) > 6:
        return ", ".join(names[:6]) + ", et al"
    return ", ".join(names)


def license_name(work):
    for entry in work.get("license") or []:
        url = entry.get("URL") or ""
        for fragment, name in LICENSE_NAMES.items():
            if fragment in url:
                return name
    return ""


def updates_of(work):
    """Retractions, corrections and similar notices pointing at this record."""
    notices = []
    for entry in work.get("update-to") or []:
        kind = (entry.get("type") or "update").replace("-", " ")
        doi = entry.get("DOI") or ""
        notices.append("%s: https://doi.org/%s" % (kind, doi) if doi else kind)
    return notices


def build_card(doi, work):
    title = clean((work.get("title") or [""])[0])
    journal = clean((work.get("container-title") or [""])[0])
    people = authors_of(work)
    year = year_of(work)
    volume = work.get("volume") or ""
    issue = work.get("issue") or ""
    pages = work.get("page") or work.get("article-number") or ""
    resolved = work.get("DOI") or doi
    return {
        "doi": resolved,
        "url": "https://doi.org/" + resolved,
        "title": title,
        "authors": [{"family": f, "given": g} for f, g in people],
        "journal": journal,
        "year": year,
        "volume": volume,
        "issue": issue,
        "pages": pages,
        "type": work.get("type") or "",
        "publisher": work.get("publisher") or "",
        "cited_by_crossref": work.get("is-referenced-by-count"),
        "license": license_name(work),
        "abstract": clean(work.get("abstract") or ""),
        "apa": apa_authors(people),
        "vancouver": vancouver_authors(people),
        "notices": updates_of(work),
    }


def short_line(card):
    """One-line credit, the way you would put a source under a video."""
    people = card["authors"]
    if not people:
        who = ""
    elif len(people) == 1:
        who = people[0]["family"]
    elif len(people) == 2:
        who = "%s & %s" % (people[0]["family"], people[1]["family"])
    else:
        who = "%s et al." % people[0]["family"]
    parts = [who] if who else []
    if card["year"] != "n.d.":
        if parts:
            parts[-1] = "%s (%s)" % (parts[-1], card["year"])
        else:
            parts.append("(%s)" % card["year"])
    if card["journal"]:
        parts.append(card["journal"])
    return "Source: %s. %s" % (", ".join(parts), card["url"])


def render_markdown(card, include_abstract=True):
    lines = ["### %s" % (card["title"] or "(no title in Crossref)"), ""]
    rows = [
        ("Authors", card["apa"]),
        ("Journal", card["journal"]),
        ("Year", card["year"]),
        ("Volume / issue / pages", " / ".join(b for b in [card["volume"], card["issue"], card["pages"]] if b)),
        ("Type", card["type"]),
        ("Publisher", card["publisher"]),
        ("Cited by (Crossref)", str(card["cited_by_crossref"]) if card["cited_by_crossref"] is not None else ""),
        ("Licence", card["license"]),
        ("DOI", card["url"]),
    ]
    for label, value in rows:
        if value:
            lines.append("- **%s:** %s" % (label, value))
    lines.append("")
    if card["notices"]:
        lines.append("> **Notice:** this record has an update - " + "; ".join(card["notices"]))
        lines.append("")
    lines.append("**APA:** %s" % apa_reference(card))
    lines.append("")
    lines.append("**Vancouver:** %s" % vancouver_reference(card))
    lines.append("")
    lines.append("**Source line:** %s" % short_line(card))
    if include_abstract and card["abstract"]:
        lines.extend(["", "**Abstract:** %s" % card["abstract"]])
    return "\n".join(lines).rstrip() + "\n"


def apa_reference(card):
    authors = card["apa"]
    year = card["year"] if card["year"] != "n.d." else "n.d."
    bits = []
    if authors:
        bits.append(authors + " ")
    bits.append("(%s). " % year)
    if card["title"]:
        bits.append(card["title"].rstrip(".") + ". ")
    if card["journal"]:
        bits.append(card["journal"])
        tail = []
        if card["volume"]:
            tail.append(card["volume"])
        if card["issue"]:
            tail.append("(%s)" % card["issue"])
        if card["pages"]:
            tail.append(", " + card["pages"])
        if tail:
            bits.append(", " + "".join(tail))
        bits.append(". ")
    bits.append(card["url"])
    return "".join(bits)


def vancouver_reference(card):
    bits = []
    if card["vancouver"]:
        bits.append(card["vancouver"] + ". ")
    if card["title"]:
        bits.append(card["title"].rstrip(".") + ". ")
    if card["journal"]:
        bits.append(card["journal"] + ". ")
    bits.append(card["year"])
    if card["volume"]:
        bits.append(";" + card["volume"])
        if card["issue"]:
            bits.append("(%s)" % card["issue"])
        if card["pages"]:
            bits.append(":" + card["pages"])
    bits.append(". doi:" + card["doi"])
    return "".join(bits)


def slugify(doi):
    return re.sub(r"[^A-Za-z0-9._-]+", "_", doi).strip("_") or "card"


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="Turn one or more DOIs into citation cards, using the Crossref API."
    )
    parser.add_argument("doi", nargs="+", help="DOI, for example 10.1038/s41586-020-2649-2")
    parser.add_argument("--short", action="store_true", help="print only the one-line source credit")
    parser.add_argument("--json", action="store_true", help="print the card as JSON")
    parser.add_argument("--no-abstract", action="store_true", help="leave the abstract out of the card")
    parser.add_argument("--out-dir", help="also write each card to <out-dir>/<doi>.md")
    args = parser.parse_args(argv)

    if args.out_dir:
        os.makedirs(args.out_dir, exist_ok=True)

    failures = 0
    for doi in args.doi:
        try:
            card = build_card(doi, fetch_work(doi))
        except (LookupError, RuntimeError) as exc:
            failures += 1
            print("error: %s" % exc, file=sys.stderr)
            continue
        if args.json:
            print(json.dumps(card, indent=2, ensure_ascii=False))
        elif args.short:
            print(short_line(card))
        else:
            print(render_markdown(card, include_abstract=not args.no_abstract))
        if args.out_dir:
            path = os.path.join(args.out_dir, slugify(card["doi"]) + ".md")
            with open(path, "w", encoding="utf-8") as handle:
                handle.write(render_markdown(card, include_abstract=not args.no_abstract))
            print("written: %s" % path, file=sys.stderr)
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
