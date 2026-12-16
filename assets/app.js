{
  const esc = s => String(s).replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
  const slug = new URLSearchParams(location.search).get('c');
  const prose = document.getElementById('prose');

  // Block file: front matter, an intro, then "## Artist • Title • Year" tracks.
  const parseBlock = text => {
    const m = text.match(/^---\n([\s\S]*?)\n---\n([\s\S]*)$/);
    if (!m) return null;
    const meta = {};
    m[1].split('\n').forEach(line => {
      const i = line.indexOf(':');
      if (i > 0) meta[line.slice(0, i).trim()] = line.slice(i + 1).trim();
    });
    const parts = m[2].split(/^## /m);
    const intro = parts.shift().trim();
    const tracks = parts.map(p => {
      const nl = p.indexOf('\n');
      return { head: p.slice(0, nl).trim(), text: p.slice(nl + 1).trim() };
    });
    return { meta, intro, tracks };
  };

  const blockHTML = b => {
    const list = esc(b.meta.playlist || '');
    return `<details class="block" data-list="${list}">
      <summary><span>${esc(b.meta.title)}<small>${esc(b.meta.type || '')} · five tracks</small></span></summary>
      <div class="body">
        <p class="intro"><b>${esc(b.meta.type)} •</b> ${esc(b.intro)}</p>
        <div class="player"></div>
        <p class="yt"><a href="https://www.youtube.com/playlist?list=${list}">Open the playlist on YouTube</a></p>
        ${b.tracks.map(t => `<div class="track"><h3>${esc(t.head)}</h3><p>${esc(t.text)}</p></div>`).join('')}
      </div>
    </details>`;
  };

  // Insert a block at the end of the section whose heading contains `after`.
  const placeBlock = (html, after) => {
    const heads = [...prose.querySelectorAll('h2')];
    const h = heads.find(x => x.textContent.includes(after));
    const tpl = document.createElement('template');
    tpl.innerHTML = html.trim();
    const node = tpl.content.firstChild;
    if (!h) { prose.appendChild(node); return; }
    let el = h.nextElementSibling;
    while (el && el.tagName !== 'H2' && el.tagName !== 'HR') el = el.nextElementSibling;
    el ? prose.insertBefore(node, el) : prose.appendChild(node);
  };

  const load = async () => {
    const list = await (await fetch('chapters.json')).json();
    const ch = list.find(c => c.slug === slug) || list[0];
    document.title = `${ch.title} · Common Ancestors`;
    document.getElementById('kicker').textContent = `Chapter ${ch.num}`;
    document.getElementById('title').textContent = ch.title;
    document.getElementById('years').textContent = ch.years;
    document.getElementById('ver').textContent = `Published ${ch.version}`;

    const md = await (await fetch(ch.file)).text();
    prose.innerHTML = marked.parse(md);

    // Field notes: the italic paragraphs before the first rule.
    const notes = document.createElement('div');
    notes.className = 'notes';
    while (prose.firstElementChild && prose.firstElementChild.tagName === 'P') {
      notes.appendChild(prose.firstElementChild);
    }
    prose.prepend(notes);
    notes.querySelectorAll('p').forEach(p => {
      const em = p.querySelector(':scope > em:only-child');
      if (em) p.textContent = em.textContent;
    });

    for (const f of ch.blocks || []) {
      const b = parseBlock(await (await fetch(f)).text());
      if (b) placeBlock(blockHTML(b), b.meta.after || '');
    }

    // Load the player only when a block is opened.
    prose.querySelectorAll('details.block').forEach(d => {
      d.addEventListener('toggle', () => {
        const box = d.querySelector('.player');
        if (d.open && !box.firstChild && d.dataset.list) {
          const f = document.createElement('iframe');
          f.src = `https://www.youtube-nocookie.com/embed/videoseries?list=${encodeURIComponent(d.dataset.list)}`;
          f.title = 'Playlist';
          f.allow = 'autoplay; encrypted-media; picture-in-picture';
          f.allowFullscreen = true;
          box.appendChild(f);
        }
      });
    });
  };

  load().catch(() => { document.getElementById('title').textContent = 'Could not load this chapter.'; });
}
