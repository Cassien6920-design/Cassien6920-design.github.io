#!/usr/bin/env python3
"""Convert Notion ZIPs and maintain Chirpy course indexes. Python 3.9+."""
import argparse
import datetime as dt
import hashlib
import json
import posixpath
import re
import sys
import unicodedata
import zipfile
from pathlib import Path, PurePosixPath
from urllib.parse import unquote, urlsplit

COURSES = {'NA': ('na', 'Numerical Analysis'), 'ADS': ('ads', 'ADS'),
           'OOP': ('oop', 'Object-Oriented Programming'), 'CS106L': ('cs106l', 'CS106L'),
           'CS': ('cs', 'Computer Systems')}
SLUG = re.compile(r'[a-z0-9]+(?:-[a-z0-9]+)*\Z')
META = re.compile(r'^(Created|Last edited time|Last edited|Class|Tags|Status|Updated):\s*(.*)$')
FENCE = re.compile(r'^\s*(`{3,}|~{3,})')
INLINE = re.compile(r'(?<![\\$])\$(?!\$)([^$\n]+?)(?<!\\)\$(?!\$)')
PROTECTED = re.compile(r'(`+)([^\n]*?)\1|(?<![\\$])\$\$.*?\$\$|!?\[[^\]\n]*\]\([^\n)]*\)')
IMAGE = re.compile(r'!\[([^\]\n]*)\]\(([^)\n]+)\)')
LIST = re.compile(r'^\s*(?:[-+*]|\d+[.)])\s+')

def slugify(value):
    return re.sub(r'[^a-z0-9]+', '-', unicodedata.normalize('NFKD', value).encode('ascii', 'ignore').decode().lower()).strip('-')

def checked_slug(value):
    if not SLUG.fullmatch(value):
        raise ValueError('Use lowercase letters, digits and hyphens for slugs.')
    return value

def metadata(text):
    lines = text.splitlines()
    if not lines or not lines[0].startswith('# '):
        raise ValueError('Expected the Notion export to start with a # title.')
    title = lines.pop(0)[2:].strip()
    props = {}
    while lines:
        if not lines[0].strip():
            lines.pop(0)
        elif (m := META.match(lines[0])):
            props[m[1]] = m[2]
            lines.pop(0)
        else:
            break
    return title, props, lines

def inline_math(line):
    def convert(s):
        return INLINE.sub(lambda m: '$$ ' + m[1].strip() + ' $$', s)
    result, last = [], 0
    for m in PROTECTED.finditer(line):
        result.extend((convert(line[last:m.start()]), m[0]))
        last = m.end()
    result.append(convert(line[last:]))
    return ''.join(result)

def transform(lines, image_replacer):
    out = []
    fence = None
    display = False
    for line in lines:
        f = FENCE.match(line)
        if fence:
            out.append(line)
            if f and f[1][0] == fence[0] and len(f[1]) >= len(fence) and not line[f.end():].strip():
                fence = None
            continue
        if display:
            out.append(line)
            if line.strip() == '$$':
                display = False
            continue
        if f:
            fence = f[1]
            out.append(line)
            continue
        if line.strip() == '$$':
            display = True
            out.append(line)
            continue
        # Preserve original hierarchy and list indentation; demote headings one level.
        line = re.sub(r'^(#{1,5})(?=\s)', r'\1#', line)
        # Only rewrite images outside inline code spans.
        segments = re.split(r'(`+[^`\n]*`+)', line)
        line = ''.join(s if s.startswith('`') else IMAGE.sub(image_replacer, s) for s in segments)
        line = inline_math(line)
        # Chirpy's list escape is needed when a list item starts with inline math.
        line = re.sub(r'^(\s*(?:[-+*]|\d+[.)])\s+)\$\$(?=\s)', lambda m: m[1]+r'\$$', line)
        # A standalone inline formula at the start of a continuation paragraph
        # must not be escaped outside an explicit list marker.
        out.append(line)
    if fence or display:
        raise ValueError('Unclosed code fence or display math; inspect source before conversion.')
    return '\n'.join(out).strip() + '\n'


INDEX_START = '<!-- course-index:start -->'
INDEX_END = '<!-- course-index:end -->'

def front_title(text):
    m = re.match(r'\A---\s*\n(.*?)\n---\s*\n', text, re.S)
    if not m:
        raise ValueError('A course post has no valid front matter.')
    title = re.search(r'^title:\s*(.+)$', m[1], re.M)
    if not title:
        raise ValueError('A course post has no title.')
    value = title[1].strip()
    if value.startswith('"'):
        try:
            return json.loads(value)
        except json.JSONDecodeError:
            return value.strip('"')
    if value.startswith("'") and value.endswith("'"):
        return value[1:-1].replace("''", "'")
    return value

def course_index(repo, course, category, pending, date):
    """Build an index from numbered post filenames, including pending imports."""
    pattern = re.compile(r'^\d{4}-\d{2}-\d{2}-'+re.escape(course)+r'-(chapter|lecture)-(\d+)\.md$')
    candidates = {p.relative_to(repo): p.read_bytes() for p in (repo/'_posts').glob('*.md') if pattern.fullmatch(p.name)}
    candidates.update({p: data for p,data in pending.items() if p.parent == Path('_posts') and pattern.fullmatch(p.name)})
    entries = {}
    for path, data in candidates.items():
        m = pattern.fullmatch(path.name)
        key = (m[1], int(m[2]))
        if key in entries:
            raise ValueError('Duplicate course chapter/lecture number: '+path.name)
        title = front_title(data.decode('utf-8-sig'))
        title = re.sub(r'^[^:]+:\s*(?=(?:Chapter|Lecture)\s)', '', title, flags=re.I)
        title = title.replace('\\', '\\\\').replace('[', r'\[').replace(']', r'\]')
        slug = path.name[11:-3]
        entries[key] = f'- [{title}](/posts/{slug}/)'
    rows = '\n'.join(entries[key] for key in sorted(entries)) or '_No published chapters or lectures yet._'
    block = INDEX_START+'\n\n'+rows+'\n\n'+INDEX_END
    indexes = sorted((repo/'_posts').glob(f'????-??-??-{course}-index.md'))
    if len(indexes)>1:
        raise ValueError('Multiple course indexes found; resolve them manually.')
    if indexes:
        path = indexes[0].relative_to(repo)
        original = indexes[0].read_text(encoding='utf-8')
        if INDEX_START in original or INDEX_END in original:
            if original.count(INDEX_START)!=1 or original.count(INDEX_END)!=1 or original.index(INDEX_START)>original.index(INDEX_END):
                raise ValueError('Invalid managed course index markers: '+str(path))
            updated = original[:original.index(INDEX_START)]+block+original[original.index(INDEX_END)+len(INDEX_END):]
        else:
            # Adopt only the simple link-list section from the tutorial. Never erase prose.
            m = re.search(r'^## Course Contents[ \t]*\n(.*?)(?=^#{1,2} |\Z)', original, re.M|re.S)
            if not m or any(not re.fullmatch(r'\s*- \[.*\]\(/posts/[a-z0-9-]+/\)\s*',line) for line in m[1].splitlines() if line.strip()):
                raise ValueError('Existing index has custom content. Add course-index:start/end HTML comment markers around the generated list manually: '+str(path))
            updated = original[:m.start(1)]+'\n'+block+'\n\n'+original[m.end(1):]
    else:
        path = Path('_posts')/f'{date}-{course}-index.md'
        front = '\n'.join(['---','title: '+json.dumps(category+' — Course Index',ensure_ascii=False),f'date: {date} 00:00:00 +0800','categories: '+json.dumps(['Course Notes',category],ensure_ascii=False),'tags: '+json.dumps([course]),'toc: false','---','', '## Introduction','',f'Personal study notes on {category}.','','## Course Contents',''])
        updated = front+'\n'+block+'\n'
    return path, updated.encode('utf-8')

def write_outputs(repo, outputs, a, managed_index=None, warnings=()):
    for rel,data in outputs.items():
        path = repo/rel
        if not path.resolve().is_relative_to(repo):
            raise ValueError('Output path escapes repository: '+str(rel))
        status = 'unchanged' if path.is_file() and path.read_bytes()==data else 'replace' if path.exists() else 'new'
        print(f'{status:9} {rel}')
        if status=='replace' and rel!=managed_index and not a.replace and not a.dry_run:
            raise ValueError('Existing file differs. Use --replace only after reviewing the preview.')
    for w in sorted(set(warnings)):
        print('Warning:',w)
    if a.dry_run:
        print('Dry run: no files written.')
        return
    for rel,data in outputs.items():
        path = repo/rel
        path.parent.mkdir(parents=True,exist_ok=True)
        if not path.exists() or path.read_bytes()!=data:
            path.write_bytes(data)
    print('Done. Review git diff / git status before committing. No Git commands were run.')

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('zipfile', type=Path, nargs='?')
    p.add_argument('--index-only', metavar='COURSE', help='Refresh a course index without importing a ZIP')
    p.add_argument('--no-index', action='store_true', help='Import the note without updating its index')
    p.add_argument('--repo', type=Path, default=Path.home()/'Documents'/'Cassien6920-design.github.io')
    p.add_argument('--slug', help='Stable post identifier, e.g. na-chapter-02')
    p.add_argument('--course', help='Course code, e.g. NA or ADS')
    p.add_argument('--category', help='Override course category name')
    p.add_argument('--date', help='Publication date YYYY-MM-DD; defaults to today or existing post date')
    p.add_argument('--tags', default='', help='Comma-separated tags')
    p.add_argument('--replace', action='store_true', help='Explicitly allow replacing existing generated files')
    p.add_argument('--dry-run', action='store_true', help='Preview paths without writing anything')
    a = p.parse_args()
    repo = a.repo.expanduser().resolve()
    if not (repo/'_posts').is_dir() or not (repo/'_config.yml').is_file():
        raise ValueError('Repository path must contain _posts/ and _config.yml.')
    if a.index_only:
        if a.zipfile or a.no_index:
            p.error('--index-only cannot be combined with a ZIP or --no-index')
        code = a.index_only.strip().upper()
        if code not in COURSES:
            p.error('Unknown course code: '+code)
        course, category = COURSES[code]
        date = dt.date.fromisoformat(a.date or dt.date.today().isoformat()).isoformat()
        path, data = course_index(repo, course, a.category or category, {}, date)
        write_outputs(repo, {path:data}, a, path)
        return
    if not a.zipfile:
        p.error('Provide a ZIP or --index-only COURSE')
    with zipfile.ZipFile(a.zipfile.expanduser()) as z:
        names = {i.filename for i in z.infolist() if not i.is_dir() and '__MACOSX/' not in i.filename}
        pages = sorted(n for n in names if n.lower().endswith('.md'))
        if len(pages) != 1:
            raise ValueError(f'Expected exactly one Markdown page, found {len(pages)}. Export a single page without subpages.')
        source = pages[0]
        title, props, lines = metadata(z.read(source).decode('utf-8-sig'))
        code = (a.course or props.get('Class') or title.split(':', 1)[0]).strip().upper()
        course, category = COURSES.get(code, (slugify(code) or 'general', code or 'General'))
        category = a.category or category
        if a.slug:
            slug = checked_slug(a.slug)
        else:
            m = re.match(r'\s*(?:[^:]+:\s*)?(Chapter|Lecture)\s+(\d+)\b', title, re.I)
            slug = f'{course}-{m[1].lower()}-{int(m[2]):02d}' if m else slugify(title)
            checked_slug(slug)
        existing = sorted((repo/'_posts').glob(f'????-??-??-{slug}.md'))
        if len(existing) > 1:
            raise ValueError('Multiple existing posts share this slug. Resolve manually.')
        date = a.date or (existing[0].name[:10] if existing else dt.date.today().isoformat())
        date = dt.date.fromisoformat(date).isoformat()
        post = Path('_posts')/f'{date}-{slug}.md'
        if existing and existing[0] != repo/post:
            raise ValueError('Existing post uses another date. Keep its date to avoid duplicate posts.')
        asset_dir = Path('assets/img/notes')/course/slug.removeprefix(course+'-')
        # Match the previously used layout for numbered course chapters/lectures.
        asset_dir = asset_dir.parent / re.sub(r'^(chapter|lecture)-(\d+)$', r'\1\2', asset_dir.name)
        outputs = {}
        warnings = []
        def image(m):
            alt, target = m.groups()
            parsed = urlsplit(target)
            if parsed.scheme or parsed.netloc:
                warnings.append('External image retained: '+target)
                return m[0]
            path = posixpath.normpath(posixpath.join(posixpath.dirname(source), unquote(parsed.path)))
            if path not in names:
                raise ValueError('Image not found in export: '+target)
            data = z.read(path)
            original = PurePosixPath(path)
            name = (slugify(original.stem) or 'image') + original.suffix.lower()
            dest = asset_dir/name
            if dest in outputs and outputs[dest] != data:
                dest = asset_dir/(Path(name).stem+'-'+hashlib.sha256(data).hexdigest()[:10]+Path(name).suffix)
            outputs[dest] = data
            return f'![{alt}](/{dest.as_posix()})'
        body = transform(lines, image)
        tags = [t.strip() for t in a.tags.split(',') if t.strip()] or [course]
        front = '\n'.join(['---', 'title: '+json.dumps(title, ensure_ascii=False),
             f'date: {date} 00:00:00 +0800',
             'categories: '+json.dumps(['Course Notes', category], ensure_ascii=False),
             'tags: '+json.dumps(tags, ensure_ascii=False), 'math: true', 'toc: true',
             'render_with_liquid: false', '---', '', ''])
        outputs[post] = (front+body).encode('utf-8')
        managed_index = None
        if not a.no_index and re.fullmatch(re.escape(course)+r'-(chapter|lecture)-\d+', slug):
            managed_index, index_data = course_index(repo, course, category, outputs, date)
            outputs[managed_index] = index_data
        write_outputs(repo, outputs, a, managed_index, warnings)

if __name__ == '__main__':
    try:
        main()
    except (ValueError, OSError, zipfile.BadZipFile, UnicodeError) as exc:
        print('Error:', exc, file=sys.stderr)
        sys.exit(1)
