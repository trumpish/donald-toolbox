#!/usr/bin/env python3
"""Search papers across Crossref, Europe PMC and arXiv. No API key needed.

Optional environment variable:
    CONTACT_EMAIL  if set, sent to Crossref as the polite-pool `mailto`
                   parameter and included in the User-Agent. Leave unset
                   to stay anonymous.

Examples:
    search.py "large language model agents"
    search.py "large language model agents" --recent-days 30 --abstracts
"""
import argparse
import datetime
import json
import os
import re
import sys
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET

CONTACT_EMAIL = os.environ.get("CONTACT_EMAIL", "")
_UA = "paper-search/0.1" + (f" (mailto:{CONTACT_EMAIL})" if CONTACT_EMAIL else "")
HEADERS = {"User-Agent": _UA}


def get(url):
    req = urllib.request.Request(url, headers=HEADERS)
    with urllib.request.urlopen(req, timeout=30) as resp:
        return resp.read()


def clean(text, limit=420):
    text = re.sub(r"<[^>]+>", " ", text or "")
    text = " ".join(text.split())
    return text[:limit].rstrip() + ("…" if len(text) > limit else "")


def crossref(query, n, since=None):
    # Crossref date-sorting surfaces junk future-dated metadata, so in recent
    # mode fetch a larger relevance-ranked pool and filter dates client-side.
    params = {
        "query": query,
        "rows": n * 4 if since else n,
        "select": "title,DOI,published,container-title,author,abstract",
    }
    if CONTACT_EMAIL:
        params["mailto"] = CONTACT_EMAIL
    url = "https://api.crossref.org/works?" + urllib.parse.urlencode(params)
    items = json.loads(get(url))["message"]["items"]
    out = []
    for it in items:
        parts = (it.get("published", {}).get("date-parts") or [[None]])[0]
        date = "-".join(
            f"{p:02d}" if i else str(p) for i, p in enumerate(parts) if p
        )
        authors = ", ".join(
            " ".join(filter(None, [a.get("given"), a.get("family")]))
            for a in it.get("author", [])[:4]
        )
        if since and not (since <= date <= datetime.date.today().isoformat()):
            continue
        out.append(
            {
                "source": "Crossref",
                "title": (it.get("title") or [""])[0],
                "year": parts[0],
                "date": date,
                "authors": authors,
                "venue": (it.get("container-title") or [""])[0],
                "abstract": clean(it.get("abstract", "")),
                "url": "https://doi.org/" + it["DOI"] if it.get("DOI") else "",
            }
        )
    return out[:n]


def europepmc(query, n, since=None):
    if since:
        query = f"({query}) AND FIRST_PDATE:[{since} TO 3000-01-01]"
    url = "https://www.ebi.ac.uk/europepmc/webservices/rest/search?" + (
        urllib.parse.urlencode(
            {"query": query, "format": "json", "pageSize": n, "resultType": "core"}
        )
    )
    res = json.loads(get(url))["resultList"]["result"]
    return [
        {
            "source": "Europe PMC",
            "title": r.get("title", ""),
            "year": r.get("pubYear"),
            "date": r.get("firstPublicationDate", ""),
            "authors": r.get("authorString", ""),
            "venue": r.get("journalInfo", {}).get("journal", {}).get("title", ""),
            "abstract": clean(r.get("abstractText", "")),
            "url": ("https://doi.org/" + r["doi"]) if r.get("doi") else "",
        }
        for r in res
    ]


def arxiv(query, n, since=None):
    url = "https://export.arxiv.org/api/query?" + urllib.parse.urlencode(
        {
            "search_query": 'all:"' + query + '"',
            "start": 0,
            "max_results": n,
            "sortBy": "submittedDate",
            "sortOrder": "descending",
        }
    )
    root = ET.fromstring(get(url))
    ns = {"a": "http://www.w3.org/2005/Atom"}
    out = []
    for entry in root.findall("a:entry", ns):
        date = (entry.findtext("a:published", "", ns) or "")[:10]
        if since and date < since:
            continue
        authors = ", ".join(
            a.findtext("a:name", "", ns) for a in entry.findall("a:author", ns)[:4]
        )
        out.append(
            {
                "source": "arXiv",
                "title": " ".join(entry.findtext("a:title", "", ns).split()),
                "year": date[:4],
                "date": date,
                "authors": authors,
                "venue": "arXiv",
                "abstract": clean(entry.findtext("a:summary", "", ns)),
                "url": entry.findtext("a:id", "", ns),
            }
        )
    return out


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("query")
    parser.add_argument("-n", type=int, default=5, help="results per source")
    parser.add_argument(
        "--recent-days",
        type=int,
        default=0,
        help="only papers published within this many days, newest first",
    )
    parser.add_argument(
        "--abstracts", action="store_true", help="print abstract snippets"
    )
    args = parser.parse_args()

    since = None
    if args.recent_days:
        since = (
            datetime.date.today() - datetime.timedelta(days=args.recent_days)
        ).isoformat()

    seen, rows = set(), []
    for fn in (crossref, europepmc, arxiv):
        try:
            for row in fn(args.query, args.n, since):
                key = row["title"].lower()[:80]
                if row["title"] and key not in seen:
                    seen.add(key)
                    rows.append(row)
        except Exception as exc:  # noqa: BLE001 - one bad source must not kill the rest
            print(f"[{fn.__name__} failed: {exc}]", file=sys.stderr)
    if since:
        rows.sort(key=lambda r: r.get("date") or "", reverse=True)

    for row in rows:
        when = row.get("date") or row.get("year") or ""
        print(f"- [{row['source']}] {row['title']} ({when}) {row['venue']}")
        if row.get("authors"):
            print(f"  {row['authors']}")
        print(f"  {row['url']}")
        if args.abstracts and row.get("abstract"):
            print(f"  {row['abstract']}")
    print(
        f"\n{len(rows)} results for: {args.query}"
        + (f" since {since}" if since else "")
    )


if __name__ == "__main__":
    main()
