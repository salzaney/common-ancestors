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
<header class="bar"><div class="wrap"><a href="./">Common Ancestors</a><span>{right}</span></div></header>
"""

PLAYER_JS = """<script>
document.querySelectorAll('details.block').forEach(function (d) {
  d.addEventListener('toggle', function () {
    var box = d.querySelector('.player');
    if (!d.open || !box || box.firstChild || !d.dataset.list) return;
    var f = document.createElement('iframe');
    f.src = 'https://www.youtube-nocookie.com/embed/videoseries?list=' + encodeURIComponent(d.dataset.list);
    f.title = 'Playlist';
    f.setAttribute('allow', 'autoplay; encrypted-media; picture-in-picture');
    f.setAttribute('allowfullscreen', '');
    box.appendChild(f);
  });
});
</script>"""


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
    return f"""
<details class="block" data-list="{lst}">
  <summary><span>{esc(meta.get('title', ''))}<small>{esc(meta.get('type', ''))} · {len(tracks)} tracks</small></span></summary>
  <div class="body">
    <p class="intro"><b>{esc(meta.get('type', ''))} •</b> {esc(intro)}</p>
    <div class="player"></div>
    <p class="yt"><a href="https://www.youtube.com/playlist?list={lst}">Open the playlist on YouTube</a></p>
    {rows}
  </div>
</details>
"""


def build_chapter(ch):
    md = (ROOT / ch["file"]).read_text()
    body = markdown.markdown(md, extensions=["extra"])

    # Field notes: the italic paragraphs before the first rule.
    first_hr = body.find("<hr")
    notes, rest = body[:first_hr], body[first_hr:]
    notes = re.sub(r"<p><em>(.*?)</em></p>", r"<p>\1</p>", notes, flags=re.S)
    body = f'<div class="notes">{notes}</div>{rest}'

    # Each block closes the section whose heading contains its `after` words.
    for f in ch.get("blocks", []):
        meta, intro, tracks = parse_block((ROOT / f).read_text())
        bh = block_html(meta, intro, tracks)
        after = meta.get("after", "")
        heads = [m for m in re.finditer(r"<h2>(.*?)</h2>", body) if after and after in html.unescape(m.group(1))]
        if heads:
            start = heads[0].end()
            nxt = re.compile(r"<h2>|<hr").search(body, start)
            pos = nxt.start() if nxt else len(body)
        else:
            pos = len(body)
        body = body[:pos] + bh + body[pos:]

    page = HEAD.format(title=f"{esc(ch['title'])} · Common Ancestors", right=f"Published {esc(ch['version'])}")
    page += f"""<main class="wrap">
  <section class="head">
    <p class="kicker">Chapter {ch['num']}</p>
    <h1>{esc(ch['title'])}</h1>
    <p class="meta">{esc(ch['years'])}</p>
  </section>
  <article class="prose">
{body}
  </article>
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
    page = HEAD.format(title="Common Ancestors", right="Reader preview")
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
    for ch in chapters:
        build_chapter(ch)
    build_index(chapters)
    print("built", [c["slug"] for c in chapters])
