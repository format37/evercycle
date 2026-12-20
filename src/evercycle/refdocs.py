"""The Strudel documentation as plain Markdown and RAG chunks, at the release the engine runs.

    git clone https://codeberg.org/uzu/strudel.git data/docs/strudel-src
    git -C data/docs/strudel-src checkout <the commit of the @strudel/core tag in engine/node_modules>
    jsdoc packages/ --template jsdoc-json --destination ../doc.json -c jsdoc/jsdoc.config.json   # in strudel-src
    python -m evercycle.refdocs build data/docs/strudel-src --doc-json data/docs/doc.json --out data/docs/strudel

Writes `pages/` (one file a docs page: the website's MDX with every MiniRepl as a ```js block and
every JsDoc tag replaced by that function's reference), `functions/` (one file a documented
function: description, synonyms, parameters, examples), `chunks.jsonl` (one record a page section
or a function, for a retrieval index) and `README.md` (source, commit, counts, licence).
The docs are AGPL-3.0-or-later, like Strudel.
"""

from __future__ import annotations

import argparse
import html
import json
import re
import subprocess
from pathlib import Path
from typing import Any

SECTIONS = ["workshop", "learn", "understand", "recipes", "functions", "intro", "technical-manual"]
SITE = "https://strudel.cc"


def md(text: str | None) -> str:
    """The small HTML of JSDoc descriptions as Markdown."""
    if not text:
        return ""
    t = re.sub(r"<pre[^>]*><code[^>]*>(.*?)</code></pre>", lambda m: "\n```js\n" + m.group(1).strip() + "\n```\n", text, flags=re.S)
    t = re.sub(r"<a [^>]*href=\"([^\"]+)\"[^>]*>(.*?)</a>", r"[\2](\1)", t, flags=re.S)
    for tag, mark in (("strong", "**"), ("b", "**"), ("em", "_"), ("i", "_"), ("code", "`")):
        t = re.sub(rf"<{tag}>(.*?)</{tag}>", rf"{mark}\1{mark}", t, flags=re.S)
    t = re.sub(r"<li>", "- ", t)
    t = re.sub(r"</p>|</li>|<br\s*/?>", "\n", t)
    t = re.sub(r"<[^>]+>", "", t)
    return re.sub(r"\n{3,}", "\n\n", html.unescape(t)).strip()


def documented(doc_json: Path) -> dict[str, dict[str, Any]]:
    """Documented doclets by longname and by name (the first wins)."""
    out: dict[str, dict[str, Any]] = {}
    for d in json.loads(doc_json.read_text())["docs"]:
        if d.get("undocumented") or not d.get("name") or not (d.get("description") or d.get("examples")):
            continue
        if d["name"].startswith("_"):
            continue
        for key in (d.get("longname"), d["name"]):
            if key:
                out.setdefault(key, d)
    return out


def tags_of(d: dict[str, Any]) -> list[str]:
    """The @tags of a doclet (jsdoc also keeps tags it does not know there, as objects)."""
    return [t for t in d.get("tags") or [] if isinstance(t, str)]


def function_md(d: dict[str, Any], level: int = 2) -> str:
    h = "#" * level
    lines = [f"{h} {d['name']}", ""]
    if d.get("synonyms"):
        lines += [f"Synonyms: {', '.join(d['synonyms'])}", ""]
    if tags_of(d):
        lines += [f"Tags: {', '.join(tags_of(d))}", ""]
    if d.get("description"):
        lines += [md(d["description"]), ""]
    params = d.get("params") or []
    if params:
        lines.append("Parameters:")
        for p in params:
            types = " | ".join((p.get("type") or {}).get("names", []))
            lines.append(f"- `{p.get('name', '')}`" + (f" ({types})" if types else "") + (f": {md(p.get('description'))}" if p.get("description") else ""))
        lines.append("")
    for ex in d.get("examples") or []:
        lines += ["```js", ex.strip(), "```", ""]
    return "\n".join(lines).strip() + "\n"


def page_md(text: str, docs: dict[str, dict[str, Any]], missing: set[str]) -> tuple[str, str]:
    """(title, markdown) of one MDX page."""
    title = ""
    fm = re.match(r"^---\n(.*?)\n---\n", text, flags=re.S)
    if fm:
        m = re.search(r"^title:\s*(.+)$", fm.group(1), flags=re.M)
        title = m.group(1).strip().strip("'\"") if m else ""
        text = text[fm.end():]
    text = re.sub(r"^(import|export) .*$", "", text, flags=re.M)

    def repl(m: re.Match[str]) -> str:
        code = m.group(1).strip("\n").replace("\\`", "`").replace("\\*", "*").replace("\\$", "$")
        return "\n```js\n" + code.strip() + "\n```\n"

    text = re.sub(r"<MiniRepl\b(?:(?!<MiniRepl|/>)[^`])*?tune=\{`(.*?)`\}(?:(?!<MiniRepl)[\s\S])*?/>", repl, text, flags=re.S)

    def quoted(m: re.Match[str]) -> str:  # tune={'...'}: a JS string; inside a table row it stays inline
        code = m.group(1).replace("\\'", "'")
        row = text[:m.start()].rsplit("\n", 1)[-1].lstrip().startswith("|")
        return "`" + code.replace("\\n", "; ") + "`" if row else "\n```js\n" + code.replace("\\n", "\n").strip() + "\n```\n"

    text = re.sub(r"<MiniRepl\b[^>]*?tune=\{'((?:[^'\\]|\\.)*)'\}[^>]*?/>", quoted, text)
    text = re.sub(r"<MiniRepl\b.*?/>", "", text, flags=re.S)

    def jsdoc(m: re.Match[str]) -> str:
        name = m.group(1)
        d = docs.get(name) or docs.get(name.split("#")[-1])
        if not d:
            missing.add(name)
            return ""
        return "\n" + function_md(d, level=3) + "\n"

    text = re.sub(r"<JsDoc\b[^>]*?name=\"([^\"]+)\"[^>]*?/>", jsdoc, text, flags=re.S)
    text = re.sub(r"\{/\*.*?\*/\}", "", text, flags=re.S)  # JSX comments
    text = re.sub(r"</?Box>", "", text)
    text = re.sub(r"<img [^>]*>(</img>)?", "", text)
    text = re.sub(r"<([A-Z][A-Za-z]*)\b[^>]*?/>", "", text, flags=re.S)  # interactive widgets
    text = re.sub(r"\n{3,}", "\n\n", text).strip() + "\n"
    if not title:
        h = re.search(r"^# (.+)$", text, flags=re.M)
        title = h.group(1).strip() if h else ""
    return title, text


def sections(text: str) -> list[tuple[str, str]]:
    """A page cut at its # and ## headings, never inside a code block: (heading, body)."""
    out, head, buf, fence = [], "", [], False
    for line in text.splitlines():
        if line.startswith("```"):
            fence = not fence
        if not fence and re.match(r"^#{1,2} ", line):
            if "".join(buf).strip():
                out.append((head, "\n".join(buf).strip()))
            head, buf = line.lstrip("#").strip(), [line]
        else:
            buf.append(line)
    if "".join(buf).strip():
        out.append((head, "\n".join(buf).strip()))
    return out


def build(src: Path, doc_json: Path, out: Path) -> dict[str, Any]:
    docs = documented(doc_json)
    commit = subprocess.run(["git", "-C", str(src), "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
    tags = subprocess.run(["git", "-C", str(src), "tag", "--points-at", "HEAD"], capture_output=True, text=True).stdout.split()
    (out / "pages").mkdir(parents=True, exist_ok=True)
    (out / "functions").mkdir(parents=True, exist_ok=True)
    chunks: list[dict[str, Any]] = []
    missing: set[str] = set()
    pages = 0
    root = src / "website/src/pages"
    for sec in SECTIONS:
        for f in sorted((root / sec).glob("*.mdx")):
            title, text = page_md(f.read_text(), docs, missing)
            url = f"{SITE}/{sec}/{f.stem}/"
            slug = f"{sec}-{f.stem}"
            (out / "pages" / f"{slug}.md").write_text(f"<!-- {url} -->\n{text}")
            pages += 1
            for i, (head, body) in enumerate(sections(text)):
                chunks.append({"id": f"page:{slug}:{i}", "kind": "page", "section": sec, "title": title, "heading": head,
                               "url": url, "text": body})
    seen: set[int] = set()
    for d in docs.values():
        if id(d) in seen:
            continue
        seen.add(id(d))
        body = function_md(d)
        fname = re.sub(r"[^A-Za-z0-9_.-]+", "_", d["name"])
        (out / "functions" / f"{fname}.md").write_text(body)
        chunks.append({"id": f"function:{d.get('longname', d['name'])}", "kind": "function", "section": "reference", "title": d["name"],
                       "synonyms": d.get("synonyms", []), "tags": tags_of(d),
                       "source": f"packages/{Path(d['meta']['path']).name}/{d['meta']['filename']}", "text": body})
    with (out / "chunks.jsonl").open("w") as fh:
        for c in chunks:
            c["commit"] = commit
            fh.write(json.dumps(c, ensure_ascii=False) + "\n")
    stats = {"commit": commit, "tags": tags, "pages": pages, "functions": len(seen), "chunks": len(chunks), "missing_jsdoc": sorted(missing)}
    (out / "README.md").write_text(
        "# Strudel documentation, for retrieval\n\n"
        f"Built by `python -m evercycle.refdocs` from https://codeberg.org/uzu/strudel at commit `{commit}`"
        + (f" ({', '.join(t for t in tags if 'core@' in t or 'webaudio@' in t)})" if tags else "") + ", the release the engine runs.\n\n"
        f"- `pages/`: {pages} pages of the website (workshop, learn, understand, recipes, functions, intro, technical-manual); "
        "every interactive example is a ```js block, every embedded function reference is written out.\n"
        f"- `functions/`: {len(seen)} documented functions from the JSDoc of `packages/` (the REPL's reference panel).\n"
        f"- `chunks.jsonl`: {len(chunks)} records, one a page section or a function, with `id`, `kind`, `title`, `url` or `source`, `text`.\n\n"
        "Licence: AGPL-3.0-or-later (Strudel contributors). The `technical-manual` pages are about developing Strudel itself.\n")
    return stats


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="evercycle.refdocs", description=__doc__.split("\n\n")[0])
    ap.add_argument("cmd", choices=["build"])
    ap.add_argument("src", type=Path, help="a checkout of the Strudel repository")
    ap.add_argument("--doc-json", type=Path, required=True, help="the output of the repository's jsdoc-json script")
    ap.add_argument("--out", type=Path, default=Path("data/docs/strudel"))
    a = ap.parse_args(argv)
    print(json.dumps(build(a.src, a.doc_json, a.out), indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
