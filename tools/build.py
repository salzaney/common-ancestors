import os
import hashlib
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

CSSV = hashlib.md5(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','assets','site.css'),'rb').read()).hexdigest()[:8]
HEAD = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title}</title>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Inter:wght@400;600&family=Jost:wght@400;600&family=Source+Serif+4:ital,opsz,wght@0,8..60,400;0,8..60,700;1,8..60,400&display=swap">
<link rel="icon" href="assets/logo.svg" type="image/svg+xml">
<link rel="stylesheet" href="assets/site.css?v={cssv}">
<script>try{{var v=localStorage.getItem("ca-view")||(localStorage.getItem("ca-blocks")==="off"?"text":"both");document.documentElement.classList.add("v-"+v)}}catch(e){{document.documentElement.classList.add("v-both")}}</script>
</head>
<body>
<header class="bar"><div class="wrap"><a class="brand" href="./"><svg class="logo" viewBox="-100 -100 200 200" aria-hidden="true"><circle r="66" fill="none" stroke="currentColor" stroke-width="15"/><circle r="24" fill="currentColor"/><circle cx="46.7" cy="-46.7" r="24" fill="currentColor"/></svg><span class="bt-name">Common Ancestors</span></a>{right}</div></header>
"""

VIEW = ('<div class="view" role="group" aria-label="View">'
        '<button type="button" data-view="text">Text</button>'
        '<button type="button" data-view="both">Text &amp; Music</button>'
        '<button type="button" data-view="music">Music</button></div>')

VIEW_JS = """<script>
(function(){
  var root=document.documentElement, modes=['both','text','music'];
  function cur(){for(var i=0;i<modes.length;i++)if(root.classList.contains('v-'+modes[i]))return modes[i];return 'both';}
  function sync(){var c=cur();document.querySelectorAll('[data-view]').forEach(function(b){b.setAttribute('aria-pressed',b.dataset.view===c);});}
  document.querySelectorAll('[data-view]').forEach(function(b){b.addEventListener('click',function(){
    modes.forEach(function(m){root.classList.remove('v-'+m)});root.classList.add('v-'+b.dataset.view);
    try{localStorage.setItem('ca-view',b.dataset.view)}catch(e){}sync();});});
  sync();
  var bar=document.querySelector('.bar');
  function barh(){if(bar)root.style.setProperty('--barh',bar.offsetHeight+'px');}
  barh();window.addEventListener('resize',barh);
})();
</script>"""

# Thread reading: ?t=<thread id> keeps
# the reader on one thread, so Next follows that thread's order.
PAGE_JS = """<script>
(function(){
  var T=window.CA_THREADS, num=window.CA_NUM, S=window.CA_SLUGS;
  if(!T||num===undefined)return;
  var id=new URLSearchParams(location.search).get('t'); if(!id)return;
  var th=T.filter(function(x){return x.id===id})[0]; if(!th)return;
  var i=th.chapters.indexOf(num); if(i<0)return;
  var nx=th.chapters[i+1], href, label;
  if(nx!==undefined&&S[nx]){href=S[nx].slug+'.html?t='+id;label='Chapter '+nx+': '+S[nx].title;}
  else{href='./#threads';label=null;}
  document.querySelectorAll('a.next').forEach(function(a){a.href=href;a.title=label||'Contents';a.textContent=label?'Next \\u2192':'Contents';});
  document.querySelectorAll('a.nextbtn').forEach(function(a){a.href=href;a.innerHTML=label?'Next <span></span>':'Back to the threads';if(label)a.querySelector('span').textContent=label;});
  var k=document.querySelector('.kicker'); if(k)k.textContent+=' \\u00b7 '+th.name;
})();
</script>"""


def nq(t):
    return t.translate(str.maketrans({'\u2019':"'",'\u2018':"'",'\u201c':'"','\u201d':'"'}))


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
        f'<div class="player"><iframe src="https://www.youtube.com/embed/videoseries?list={lst}" '
        f'title="{esc(meta.get("title", "Playlist"))}" loading="lazy" '
        f'allow="autoplay; encrypted-media; picture-in-picture; web-share" referrerpolicy="strict-origin-when-cross-origin" allowfullscreen></iframe></div>'
        if lst else ""
    )
    return f"""
<div class="diag dblock" id="b{esc(meta.get('id', ''))}">
  {player}
  <details class="block">
    <summary><span class="bt">{esc(meta.get('title', ''))}</span></summary>
    <div class="body">
      <p class="fnl">{esc(meta.get('type', '') or 'Music')}</p>
      {f'<p class="yt"><a href="https://www.youtube.com/playlist?list={lst}" target="_blank" rel="noopener">Open the playlist on YouTube</a></p>' if lst else ''}
      <p class="intro">{esc(intro)}</p>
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
    body = (f'<div class="notes"><p class="fnl">Field notes</p>{notes}</div>{rest}') if notes.strip() else rest

    def video(m):
        vid = m.group(1)
        return (f'<div class="diag"><div class="player"><iframe src="https://www.youtube.com/embed/{vid}" '
                f'title="Video" loading="lazy" allow="autoplay; encrypted-media; picture-in-picture; web-share" referrerpolicy="strict-origin-when-cross-origin" allowfullscreen></iframe></div></div>')
    body = re.sub(r"<p>\s*https?://(?:youtu\.be/|www\.youtube\.com/watch\?v=)([\w-]{11})[^<\s]*\s*</p>", video, body)
    def playlist(m):
        return (f'<div class="diag"><div class="player"><iframe src="https://www.youtube.com/embed/videoseries?list={m.group(1)}" '
                f'title="Playlist" loading="lazy" allow="autoplay; encrypted-media; picture-in-picture; web-share" referrerpolicy="strict-origin-when-cross-origin" allowfullscreen></iframe></div></div>')
    body = re.sub(r"<p>\s*https?://(?:www\.)?youtube\.com/playlist\?list=([\w-]+)[^<\s]*\s*</p>", playlist, body)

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
                if nq(txt.strip()).startswith(nq(anchor[:40])):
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

    empty = '' if 'class="diag' in body else '<p class="musicempty">No music in this chapter.</p>'
    if following:
        label = f"Chapter {following['num']}: {following['title']}"
        right = f'<a class="next" href="{esc(following["slug"])}.html" title="{esc(label)}">Next →</a>'
        bottom = f'<a class="nextbtn" href="{esc(following["slug"])}.html">Next <span>{esc(label)}</span></a>'
    else:
        right = '<a class="next" href="./">Contents</a>'
        bottom = '<a class="nextbtn" href="./">Back to contents</a>'
    page = HEAD.format(cssv=CSSV, title=f"{esc(ch['title'])} · Common Ancestors", right=f'<div class="barr">{VIEW}{right}</div>')
    page += f"""<main class="wrap">
  <section class="head">
    <p class="kicker">Chapter {ch['num']}</p>
    <h1>{esc(ch['title'])}</h1>
    <p class="meta">{esc(ch['years'])}</p>
  </section>
  <article class="prose">
{empty}
{body}
  </article>
  <nav class="pager">{bottom}</nav>
</main>
<script>window.CA_NUM={ch['num']};window.CA_THREADS={THREADS_JSON};window.CA_SLUGS={SLUGS_JSON};</script>
{VIEW_JS}
{PAGE_JS}
</body>
</html>
"""
    (ROOT / f"{ch['slug']}.html").write_text(page)


def build_index(chapters, threads):
    by = {c["num"]: c for c in chapters}

    def row(c, t=None):
        q = f"?t={t}" if t else ""
        return (f'<li><a href="{esc(c["slug"])}.html{q}"><span class="n">{c["num"]}</span><span>'
                f'<span class="t">{esc(c["title"])}</span><span class="y">{esc(c["years"])} · {esc(c["version"])}</span></span></a></li>')

    chap = "".join(row(c) for c in chapters)
    thr = ""
    for th in threads:
        nums = [n for n in th["chapters"] if n in by]
        items = "".join(row(by[n], th["id"]) for n in nums)
        thr += (f'<details class="thread" id="{esc(th["id"])}"><summary><h2>{esc(th["name"])}</h2>'
                f'<p class="meta">{esc(th["genres"])} · {len(nums)} chapters</p></summary><ol class="toc">{items}</ol></details>')
    first = chapters[0]["slug"] if chapters else ""
    page = HEAD.format(cssv=CSSV, title="Common Ancestors", right=f'<a class="next" href="{esc(first)}.html">Start →</a>')
    page += f"""<main class="wrap">
  <section class="head">
    <p class="kicker">The Transatlantic Recombination</p>
    <h1 class="brand"><svg class="logo" viewBox="-100 -100 200 200" aria-hidden="true"><circle r="66" fill="none" stroke="currentColor" stroke-width="15"/><circle r="24" fill="currentColor"/><circle cx="46.7" cy="-46.7" r="24" fill="currentColor"/></svg>Common Ancestors</h1>
    <p class="meta">Published chapters</p>
  </section>
  <p class="step">Read by</p>
  <div class="tabs" role="tablist">
    <button type="button" role="tab" data-tab="chapters">Chapters</button>
    <button type="button" role="tab" data-tab="threads">Threads</button>
  </div>
  <div class="panel" data-panel="chapters"><p class="lede">In the order the book is written: one evolutionary mechanism per chapter.</p><ol class="toc">{chap}</ol></div>
  <div class="panel" data-panel="threads"><p class="lede">Follow one lineage from its roots. Each thread is the same chapters, read in order, keeping only the ones that carry it.</p>{thr}</div>
</main>
<script>
(function(){{
  var tabs=document.querySelectorAll('[data-tab]'),panels=document.querySelectorAll('[data-panel]');
  function show(n){{tabs.forEach(function(t){{t.setAttribute('aria-selected',t.dataset.tab===n)}});
    panels.forEach(function(p){{p.hidden=p.dataset.panel!==n}});try{{localStorage.setItem('ca-tab',n)}}catch(e){{}}}}
  tabs.forEach(function(t){{t.addEventListener('click',function(){{show(t.dataset.tab);history.replaceState(null,'','#'+t.dataset.tab)}})}});
  var h=location.hash.slice(1),s=null;try{{s=localStorage.getItem('ca-tab')}}catch(e){{}}
  var ids=['chapters','threads'];
  show(ids.indexOf(h)>=0?h:(document.getElementById(h)?'threads':(ids.indexOf(s)>=0?s:'chapters')));
  if(document.getElementById(h))document.getElementById(h).scrollIntoView();
}})();
</script>
</body>
</html>
"""
    (ROOT / "index.html").write_text(page)


if __name__ == "__main__":
    chapters = json.loads((ROOT / "chapters.json").read_text())
    threads = json.loads((ROOT / "threads.json").read_text())
    THREADS_JSON = json.dumps(threads)
    SLUGS_JSON = json.dumps({c["num"]: {"slug": c["slug"], "title": c["title"]} for c in chapters})
    for i, ch in enumerate(chapters):
        build_chapter(ch, chapters[i + 1] if i + 1 < len(chapters) else None)
    build_index(chapters, threads)
    print("built", [c["slug"] for c in chapters])
