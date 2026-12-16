"""Build the reader site's chapter pages as finished HTML.

Run from the repository root:  python3 tools/build.py
Reads chapters.json, chapters/*.md and blocks/*.md; writes one page per
chapter at <slug>.html and rewrites index.html. No JavaScript is needed to
show the text or the blocks; a few lines only load a playlist on open.
"""
import html, json, re, pathlib
import markdown

ROOT = pathlib.Path(__file__).resolve().parent.parent
esc = html.escape

HEAD = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title}</title>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Inter:wght@400;600&family=Source+Serif+4:ital,opsz,wght@0,8..60,400;0,8..60,700;1,8..60,400&display=swap">
<link rel="stylesheet" href="assets/site.css">
</head>
<body>
<header class="bar"><div class="wrap"><a href="./">Common Ancestors</a>{right}</div></header>
"""

PLAYER_JS = ""


def parse_block(text):
    m = re.match(r"^---\n(.*?)\n---\n(.*)$", text, re.S)
    meta = {}
    for line in m.group(1).splitlines():
        if ":" in line:
            k, v = line.split(":", 1)
            meta[k.strip()] = v.strip()
    parts = re.split(r"^## ", m.group(2), flags=re.M)
    intro = parts[0].strip()
    tracks = []
    for p in parts[1:]:
        head, _, body = p.partition("\n")
        tracks.append((head.strip(), body.strip()))
    return meta, intro, tracks


def block_html(meta, intro, tracks):
    lst = esc(meta.get("playlist", ""))
    rows = "".join(
        f'<div class="track"><h3>{esc(h)}</h3><p>{esc(b)}</p></div>' for h, b in tracks
    )
    player = (
        f'<div class="player"><iframe src="https://www.youtube-nocookie.com/embed/videoseries?list={lst}" '
        f'title="{esc(meta.get("title", "Playlist"))}" loading="lazy" '
        f'allow="autoplay; encrypted-media; picture-in-picture" allowfullscreen></iframe></div>'
        if lst else ""
    )
    return f"""
<div class="diag">
  {player}
  <details class="block">
    <summary><span>{esc(meta.get('title', ''))}</span></summary>
    <div class="body">
      <p class="intro"><b>{esc(meta.get('type', ''))} •</b> {esc(intro)}</p>
      {rows}
    </div>
  </details>
</div>
"""


def build_chapter(ch, following):
    md = (ROOT / ch["file"]).read_text()
    body = markdown.markdown(md, extensions=["extra"])

    # Field notes: the italic paragraphs before the first rule.
    cuts = [i for i in (body.find("<hr"), body.find("<h2")) if i >= 0]
    first = min(cuts) if cuts else 0
    notes, rest = body[:first], body[first:]
    notes = re.sub(r"<p><em>(.*?)</em></p>", r"<p>\1</p>", notes, flags=re.S)
    notes = re.sub(r"<p>(.*?)</p>", r'<p><mark class="hl">\1</mark></p>', notes, flags=re.S)
    body = f'<div class="notes">{notes}</div>{rest}'

    def video(m):
        vid = m.group(1)
        return (f'<div class="diag"><div class="player"><iframe src="https://www.youtube-nocookie.com/embed/{vid}" '
                f'title="Video" loading="lazy" allow="autoplay; encrypted-media; picture-in-picture" allowfullscreen></iframe></div></div>')
    body = re.sub(r"<p>\s*https?://(?:youtu\.be/|www\.youtube\.com/watch\?v=)([\w-]{11})[^<\s]*\s*</p>", video, body)

    # Each block closes the section whose heading contains its `after` words.
    for f in ch.get("blocks", []):
        meta, intro, tracks = parse_block((ROOT / f).read_text())
        bh = block_html(meta, intro, tracks)
        after = meta.get("after", "")
        anchor = meta.get("anchor", "")
        if anchor:
            hit = None
            for pm in re.finditer(r"<p>(.*?)</p>", body, re.S):
                txt = html.unescape(re.sub(r"<[^>]+>", "", pm.group(1)))
                if txt.strip().startswith(anchor[:40]):
                    hit = pm
            if hit:
                body = body[:hit.end()] + bh + body[hit.end():]
                continue
        heads = [m for m in re.finditer(r"<h2>(.*?)</h2>", body) if after and after in html.unescape(m.group(1))]
        if heads:
            start = heads[0].end()
            nxt = re.compile(r"<h2>|<hr").search(body, start)
            pos = nxt.start() if nxt else len(body)
        else:
            pos = len(body)
        body = body[:pos] + bh + body[pos:]

    if following:
        label = f"Chapter {following['num']}: {following['title']}"
        right = f'<a class="next" href="{esc(following["slug"])}.html" title="{esc(label)}">Next →</a>'
        bottom = f'<a class="nextbtn" href="{esc(following["slug"])}.html">Next <span>{esc(label)}</span></a>'
    else:
        right = '<a class="next" href="./">Contents</a>'
        bottom = '<a class="nextbtn" href="./">Back to contents</a>'
    page = HEAD.format(title=f"{esc(ch['title'])} · Common Ancestors", right=right)
    page += f"""<main class="wrap">
  <section class="head">
    <p class="kicker">Chapter {ch['num']}</p>
    <h1>{esc(ch['title'])}</h1>
    <p class="meta">{esc(ch['years'])}</p>
  </section>
  <article class="prose">
{body}
  </article>
  <nav class="pager">{bottom}</nav>
</main>
{PLAYER_JS}
</body>
</html>
"""
    (ROOT / f"{ch['slug']}.html").write_text(page)


def build_index(chapters):
    items = "".join(
        f'<li><a href="{esc(c["slug"])}.html"><span class="n">{c["num"]}</span><span>'
        f'<span class="t">{esc(c["title"])}</span><span class="y">{esc(c["years"])} · {esc(c["version"])}</span></span></a></li>'
        for c in chapters
    )
    first = chapters[0]["slug"] if chapters else ""
    page = HEAD.format(title="Common Ancestors", right=f'<a class="next" href="{esc(first)}.html">Start →</a>')
    page += f"""<main class="wrap">
  <section class="head">
    <p class="kicker">The Transatlantic Recombination</p>
    <h1>Common Ancestors</h1>
    <p class="meta">Published chapters</p>
  </section>
  <ol class="toc">{items}</ol>
</main>
</body>
</html>
"""
    (ROOT / "index.html").write_text(page)


if __name__ == "__main__":
    chapters = json.loads((ROOT / "chapters.json").read_text())
    for i, ch in enumerate(chapters):
        build_chapter(ch, chapters[i + 1] if i + 1 < len(chapters) else None)
    build_index(chapters)
    print("built", [c["slug"] for c in chapters])
