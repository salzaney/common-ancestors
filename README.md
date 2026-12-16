# Common Ancestors — reader site

Static site. Netlify serves this folder as is; there is no build step.

- `chapters.json` lists published chapters: number, title, years, published version and date, the chapter file, and its diagnostic blocks.
- `chapters/NN-slug.md` is the chapter prose, exported from the chapter's Claude Doc at publish time. Prose only.
- `blocks/CCBB.md` is one diagnostic block: front matter (`id`, `chapter`, `title`, `type`, `playlist` = YouTube playlist ID, `after` = words from the section heading it follows), the block intro, then one `## Artist • Title • Year` heading per track with its annotation.
- `chapter.html?c=NN-slug` renders a chapter and places each block at the end of its section, as a toggle that loads the playlist when opened.

Each publish is one commit: "ChNN vN".
