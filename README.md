# Common Ancestors — reader site

Static site. Netlify serves this folder as is. After changing chapters.json, a chapter file or a block file, run `python3 tools/build.py` and commit the regenerated pages: each chapter becomes `<slug>.html`, finished HTML with its blocks already in place.

- `chapters.json` lists published chapters: number, title, years, published version and date, the chapter file, and its diagnostic blocks.
- `chapters/NN-slug.md` is the chapter prose, exported from the chapter's Claude Doc at publish time. Prose only.
- `blocks/CCBB.md` is one diagnostic block: front matter (`id`, `chapter`, `title`, `type`, `playlist` = YouTube playlist ID, `after` = words from the section heading it follows), the block intro, then one `## Artist • Title • Year` heading per track with its annotation.
- `<slug>.html` is the built chapter page; each block closes its section as a toggle, and the playlist loads when it is opened. `chapter.html` only redirects old links.

Each publish is one commit: "ChNN vN".
