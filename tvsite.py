# TV version of the site (/tv/): a remote-control interface for the Google TV app.
# Built from the same trip data as the main site (called from build.py), never edited by hand.
#   site/tv/index.html      — the page (template: tv/index.html)
#   site/tv/catalog.json    — trips, covers, films, counts (small, loaded at start)
#   site/tv/a/<slug>.json   — photo captions + bundle list for one album (loaded on demand)
#   site/tv/c/<slug>.webp   — 640px cover thumbnails for the cards
# Photos themselves are the main site's existing bundles (site/photos/*.json), nothing duplicated.
import os, io, json, base64, re, datetime, hashlib
from PIL import Image

# films left out of the automatic show (alternate cuts, short clips); they stay in the album
SKIP_AUTO = re.compile(r'полный фильм|вариант|Короткий клип|фрагмент', re.I)


def _thumb(dataurl, out, size=640):
    im = Image.open(io.BytesIO(base64.b64decode(dataurl.split(',', 1)[1]))).convert('RGB')
    im.thumbnail((size, size)); im.save(out, 'WEBP', quality=72, method=6)


def make(trips, covers_data, cover_paths, bundles, music, best, news):
    os.makedirs('site/tv/a', exist_ok=True); os.makedirs('site/tv/c', exist_ok=True)
    cat = []
    def album(slug, slides, bkey, mus, chapters=None):
        m = {'slides': [list(s[:3]) for s in slides], 'bundles': ['../' + f for f in bundles.get(bkey, [])],
             'music': {k: '../' + v for k, v in music[mus].items()} if mus in music else None}
        if chapters: m['ch'] = [[c['name'], c['n']] for c in chapters]
        json.dump(m, open(f'site/tv/a/{slug}.json', 'w'), ensure_ascii=False, separators=(',', ':'))
        return len(slides)
    for t in trips:
        s = t['slug']; cv = t.get('cover')
        if cv in covers_data: _thumb(covers_data[cv], f'site/tv/c/{s}.webp')
        e = dict(s=s, t=t['title'], y=t.get('year') or '', p=t.get('place') or '', c=t.get('country') or '',
                 b=t.get('blurb') or '', cv=f'c/{s}.webp' if cv in covers_data else '',
                 hero='../' + cover_paths[cv] if cv in cover_paths else '',
                 f=[[x[0], x[1], x[2], 0 if SKIP_AUTO.search(x[1]) else 1] for x in t.get('eps') or []], np=0)
        if t.get('slides'): e['np'] = album(s, t['slides'], s, t.get('music'), t.get('chapters'))
        elif t.get('gal'): e['np'] = album(s, t['gal']['slides'], 'g:' + s, t['gal'].get('music'))
        cat.append(e)
    # best shots as its own album
    _thumb(covers_data[best['cover']], 'site/tv/c/best.webp')
    bslides = [[x[0], x[1], x[2]] for x in best['slides']]
    np = album('best', bslides, 'best', best.get('music'))
    out = {'v': hashlib.md5(json.dumps(cat, ensure_ascii=False).encode()).hexdigest()[:10],
           'built': datetime.date.today().isoformat(), 'trips': cat,
           'best': dict(s='best', t=best['title'], p=best['place'], cv='c/best.webp', hero='../' + cover_paths[best['cover']], np=np),
           'news': [dict(s=n['slug'], w=n['what'], ep=n['ep']) for n in news]}
    json.dump(out, open('site/tv/catalog.json', 'w'), ensure_ascii=False, separators=(',', ':'))
    open('site/tv/index.html', 'w').write(open('tv/index.html').read().replace('__V__', out['v']))
    # self-check: every album photo must exist in its bundles, film ids unique per trip
    for e in cat + [out['best']]:
        if not e['np']: continue
        m = json.load(open(f"site/tv/a/{e['s']}.json")); have = set()
        for f in m['bundles']: have |= set(json.load(open('site/tv/' + f)).keys())
        miss = [x[0] for x in m['slides'] if x[0] not in have]
        if miss: raise SystemExit(f"tv: {e['s']}: {len(miss)} photos missing from bundles, e.g. {miss[:3]}")
    for e in cat:
        ids = [x[0] for x in e['f']]
        if len(ids) != len(set(ids)): print('tv: duplicate film in', e['s'])
    print('tv:', len(cat), 'trips,', sum(e['np'] for e in cat), 'photos,', sum(len(e['f']) for e in cat), 'films,',
          os.path.getsize('site/tv/catalog.json') // 1024, 'KB catalog')
