"""Build an isolated Jekyll source from public docs; keep Markdown as the source."""

import json
import re
import shutil
from pathlib import Path
from urllib.parse import unquote, urlsplit

import yaml

ROOT = Path(__file__).resolve().parents[1]
DOCS = ROOT / 'docs'
OUTPUT = ROOT / '_workspace/chirpy-source'
BASEURL = '/shacl-graphrag'
TABS = {
    'experiments/graphrag-scope-paper-20261130.md': ('paper', 'far fa-file-lines', 1),
    'research/series.md': ('series', 'fas fa-list-ol', 2),
    'research/evidence.md': ('evidence', 'fas fa-magnifying-glass', 3),
}


def page_url(path):
    """Retain the existing MkDocs directory URLs, including README pages."""
    name = path.relative_to(DOCS).as_posix()
    if name == 'index.md':
        return '/about/'
    if path.stem in {'index', 'README'}:
        return '/' + str(path.parent.relative_to(DOCS)).strip('.') + '/'
    return '/' + str(path.relative_to(DOCS).with_suffix('')) + '/'


def rewrite_links(body, source):
    def replace(match):
        image, label, target = match.groups()
        url = urlsplit(target)
        if url.scheme or url.netloc or target.startswith(('#', '/')):
            return match.group(0)
        dest = (source.parent / unquote(url.path)).resolve()
        if not dest.is_relative_to(DOCS) or not dest.exists():
            raise ValueError(f'{source.relative_to(ROOT)}: missing or non-doc link {target}')
        if dest.is_dir():
            dest = next((dest / n for n in ('index.md', 'README.md') if (dest / n).exists()), dest)
        if dest.suffix == '.md':
            target = BASEURL + page_url(dest)
        else:
            # Chirpy adds baseurl to image src; ordinary download links need it here.
            target = ('' if image else BASEURL) + '/' + dest.relative_to(DOCS).as_posix()
        if url.query:
            target += '?' + url.query
        if url.fragment:
            target += '#' + url.fragment
        return f'{image}[{label}]({target})'

    # Fenced examples are source text, not navigational links.
    sections = re.split(r'(^```.*?^```[^\n]*$)', body, flags=re.M | re.S)
    return ''.join(section if i % 2 else re.sub(r'(!?)\[([^\]]*)\]\(([^\s)]+)\)', replace, section)
                   for i, section in enumerate(sections))


def prepare():
    if OUTPUT.exists():
        shutil.rmtree(OUTPUT)
    shutil.copytree(ROOT / 'website', OUTPUT, ignore=shutil.ignore_patterns('Gemfile*', 'README.md', 'LICENSE'))
    (OUTPUT / '_posts').mkdir(exist_ok=True)
    (OUTPUT / '_tabs').mkdir(exist_ok=True)
    manifest = {}
    search = []
    navigation = json.loads((DOCS / 'research/navigation.json').read_text())
    entries = navigation['series']
    assert [e['order'] for e in entries] == list(range(1, len(entries) + 1))
    assert len({e['source'] for e in entries}) == len(entries)
    for entry in entries:
        entry['title'] = (DOCS / entry['source']).read_text().splitlines()[0].removeprefix('# ')
        entry['url'] = page_url(DOCS / entry['source'])
    series_by_source = {e['source']: e for e in entries}
    (OUTPUT / '_data/research.json').write_text(json.dumps(navigation, ensure_ascii=False))
    for source in sorted(DOCS.rglob('*.md')):
        relative = source.relative_to(DOCS).as_posix()
        if relative == 'README.md':
            continue
        text = source.read_text(encoding='utf-8')
        title_match = re.match(r'^# (.+)\n', text)
        if not title_match:
            raise ValueError(f'Missing title: {relative}')
        title = title_match.group(1)
        body = rewrite_links(text[title_match.end():].lstrip(), source)
        if relative == navigation['paper']:
            # Chirpy's generic page layout does not render its post-only TOC.
            # Kramdown derives a static, keyboard-accessible TOC from this body.
            body = '**논문 목차**\n\n* 목차\n{:toc}\n\n' + body
        if relative in {'research/index.md', 'research/series.md'}:
            body += '\n\n' + '\n\n'.join(
                f"{e['order']}. [{e['title']}]({BASEURL}{e['url']}) — {e['summary']}" for e in entries)
        if relative == 'research/index.md':
            # Chirpy applies its image hook to home too; keep image paths unprefixed.
            home_body = body
            (OUTPUT / '_includes/research-home.md').write_text(home_body)
        if relative in series_by_source:
            entry = series_by_source[relative]
            pos = entry['order'] - 1
            paper = BASEURL + page_url(DOCS / navigation['paper'])
            links = [f"[전체 시리즈]({BASEURL}/research/series/)",
                     f"[관련 논문 절]({paper}#{entry['paper_section']})",
                     f"[실험 기록]({BASEURL}{page_url(DOCS / entry['record'])})",
                     f"[공통 근거표]({BASEURL}/experiments/publication-evidence-20261130/)"]
            context = f"**시리즈 {entry['order']} / {len(entries)}** · " + ' · '.join(links)
            adjacent = []
            if pos:
                e = entries[pos - 1]
                adjacent.append(f"[← 이전: {e['title']}]({BASEURL}{e['url']})")
            if pos + 1 < len(entries):
                e = entries[pos + 1]
                adjacent.append(f"[다음: {e['title']} →]({BASEURL}{e['url']})")
            body = context + '\n\n' + body + '\n\n---\n\n' + ' · '.join(adjacent) + '\n'
        url = page_url(source)
        metadata = dict(title=title, layout='page', permalink=url, toc=True, render_with_liquid=False)
        if relative == 'research/evidence.md':
            metadata['layout'] = 'evidence'
        metadata['mermaid'] = bool(re.search(r'^```mermaid\s*$', body, re.M))
        if bool(re.search(r'\$\$|\$[^$\n]+\$', body)):
            metadata['math'] = True
        dated = re.match(r'(\d{4}-\d{2}-\d{2})-(.+)\.md$', source.name)
        if relative in TABS:
            name, icon, order = TABS[relative]
            dest = OUTPUT / '_tabs' / f'{name}.md'
            metadata.update(icon=icon, order=order, nav_label={'paper': 'Paper', 'series': 'Blog', 'evidence': 'Evidence'}[name])
        elif dated and source.parent.name in {'journal', 'lessons-learned'}:
            clean_title = re.sub(r'^\d{4}-\d{2}-\d{2}[ —–-]+', '', title)
            clean_title = clean_title.replace(' — ', ': ').replace('—', '·')
            metadata['title'] = clean_title
            paragraphs = [p for p in body.split('\n\n') if len(p) > 40 and not p.startswith(('#', '|', '-', '```', '<', '상태:'))]
            if paragraphs:
                raw_desc = paragraphs[0].replace('\n', ' ')
                raw_desc = re.sub(r'!?\[([^\]]+)\]\([^)]*\)', r'\1', raw_desc)
                raw_desc = re.sub(r'\*\*([^*]+)\*\*', r'\1', raw_desc)
                raw_desc = re.sub(r'\*([^*]+)\*', r'\1', raw_desc)
                raw_desc = re.sub(r'`([^`]+)`', r'\1', raw_desc)
                metadata['description'] = raw_desc.replace(' — ', ': ').replace('—', '·')
            filename = source.name
            is_review = '-review-' in filename
            if source.parent.name == 'lessons-learned':
                categories = ['시행착오', '엔지니어링']
                tags = ['lessons-learned', 'engineering']
                pin = False
            else:
                pinned_slugs = {
                    '2026-11-11-ontology-shacl-role.md',
                    '2026-11-07-manufacturing-research-map.md',
                }
                pin = filename in pinned_slugs

                if is_review:
                    categories = ['연구 일지', '문헌 리뷰']
                    tags = ['literature-review', 'survey']
                elif any(k in filename for k in ('manufacturing', 'welding', 'measurement', 'imported-definition', 'schema-management', 'backend-inference')):
                    categories = ['연구 일지', '제조·백엔드 비교']
                    tags = ['manufacturing', 'ontology', 'shacl', 'backend']
                elif any(k in filename for k in ('hybrid', 'graphrag', 'vector')):
                    categories = ['연구 일지', 'GraphRAG·검색']
                    tags = ['graphrag', 'retrieval', 'hybrid']
                elif any(k in filename for k in ('post-answer', 'paired', 'compound', 'final-answer')):
                    categories = ['연구 일지', '사후 검토·모델 평가']
                    tags = ['verification', 'llm-evaluation']
                elif any(k in filename for k in ('lifecycle', 'source-to', 'bpi2019', 'industrial', 'actionable', 'traceability')):
                    categories = ['연구 일지', '산업 데이터·규칙 생명주기']
                    tags = ['ontology', 'shacl', 'industry']
                else:
                    categories = ['연구 일지', '실험 설계·파일럿']
                    tags = ['shacl', 'research']

            dest = OUTPUT / '_posts' / source.name
            metadata.update(layout='post', date=dated[1] + ' 12:00:00 +0000',
                            categories=categories,
                            tags=tags,
                            pin=pin,
                            hidden=False)
            metadata['archive_group'] = ('기술블로그 시리즈' if relative in series_by_source else
                                         '개발 기록' if source.parent.name == 'lessons-learned' else
                                         '논문 리뷰' if is_review else '연구일지')
            if relative in series_by_source:
                metadata.update(series_order=series_by_source[relative]['order'], pin=False,
                                description=series_by_source[relative]['summary'])
        else:
            dest = OUTPUT / 'pages' / relative
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_text('---\n' + yaml.safe_dump(metadata, allow_unicode=True, sort_keys=False)
                        + '---\n\n' + body, encoding='utf-8')
        manifest[relative] = url
        search.append(dict(title=title, url=BASEURL + url,
                           categories=' > '.join(metadata.get('categories', [])),
                           tags=', '.join(metadata.get('tags', [])),
                           date=dated[1] if dated else '', content=re.sub(r'<[^>]*>', '', body)))
    # Explicit public, offline HTML artifact; never copy private workspace files.
    preview = DOCS / 'experiments/preview/index.html'
    preview_dest = OUTPUT / preview.relative_to(DOCS)
    preview_dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(preview, preview_dest)
    # Public, synthetic development demo; no evaluation gold or private workspace.
    demo = DOCS / 'experiments/evidence-report-demo'
    if demo.exists():
        shutil.copytree(demo, OUTPUT / 'experiments/evidence-report-demo', dirs_exist_ok=True)
    # Explicit public provenance demo: consumed development labels are intentionally
    # displayed separately from runtime input. Never copy the private workspace.
    actionable = DOCS / 'experiments/actionable-evidence-demo'
    if actionable.exists():
        target = OUTPUT / 'experiments/actionable-evidence-demo'
        target.mkdir(parents=True, exist_ok=True)
        for name in ('index.html', 'style.css', 'app.js', 'data.js', 'demo.json',
                     'build-manifest.json', 'Pretendard-Regular.woff2', 'OFL.txt'):
            shutil.copyfile(actionable / name, target / name)
    # Public seminar files only; the standalone deck embeds its font and examples.
    seminar = DOCS / 'experiments/seminar'
    if seminar.exists():
        shutil.copytree(seminar, OUTPUT / 'experiments/seminar', dirs_exist_ok=True)
    for source in DOCS.rglob('*.json'):
        dest = OUTPUT / source.relative_to(DOCS)
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, dest)
    # Only explicit public figure formats, never arbitrary workspace artifacts.
    for source in (DOCS / 'assets').rglob('*'):
        if source.is_file() and source.suffix.lower() in {'.svg', '.png', '.excalidraw'}:
            dest = OUTPUT / source.relative_to(DOCS)
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(source, dest)
    # Keep historical index URLs for bookmarks. Archives collects dated posts
    # and links to the separate execution-record index in its layout.
    (OUTPUT / 'pages' / 'categories.md').write_text('---\n' + yaml.safe_dump(dict(
        title='Categories', layout='categories', permalink='/categories/')) + '---\n')
    (OUTPUT / '_tabs' / 'archives.md').write_text('---\n' + yaml.safe_dump(dict(
        title='아카이브', layout='archives', icon='fas fa-box-archive',
        nav_label='Archive', order=4, permalink='/archives/')) + '---\n')
    (OUTPUT / 'tags.html').write_text('---\nlayout: tags\ntitle: Tags\npermalink: /tags/\n---\n')
    search_file = OUTPUT / 'assets/js/data/search.json'
    search_file.parent.mkdir(parents=True, exist_ok=True)
    search_file.write_text('---\nlayout: null\nrender_with_liquid: false\n---\n' + json.dumps(search, ensure_ascii=False))
    (ROOT / '_workspace/chirpy-manifest.json').write_text(json.dumps(manifest, ensure_ascii=False, indent=2))
    print(f'Prepared {len(manifest)} pages in {OUTPUT.relative_to(ROOT)}')


if __name__ == '__main__':
    prepare()
