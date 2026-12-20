# Offline copy of the published site for an external drive: opens by double-click (index.html) on any computer, no internet needed
# for photos, slideshows, music, texts, timeline. Films stay on YouTube and play only when the computer is online; the map needs internet.
# usage: python3 tools/make_offline.py <published site dir (branch main)> <output dir>
# Browsers can't fetch() files from disk (file://), so every .json data file becomes a small .json.js script, and offline.js
# (included first in every page) answers the site's fetch() calls from those scripts. It also fixes links to folders ("israel/",
# "/tv/") that on disk must point to index.html. Online (http/https) offline.js does nothing.
import os, sys, json, shutil, re, datetime

SKIP_TOP = {'.git', 'family', 't', 'og', 'PROJECT_NOTES.md', 'README.md', '.nojekyll'}
SKIP_SUB = ('en/t',)

OFFLINE_JS = r"""/* offline copy: make the site work when opened from disk (file://) */
(function(){
if(location.protocol!=='file:')return;
var me=document.currentScript&&document.currentScript.src||'';var ROOT=me.slice(0,me.lastIndexOf('/')+1);
window.__OFF={};
var nativeFetch=window.fetch;
function resp(d){return{ok:true,status:200,json:function(){return Promise.resolve(d)},text:function(){return Promise.resolve(JSON.stringify(d))}}}
window.fetch=function(u,o){
  var url=typeof u==='string'?u:(u&&u.url)||String(u);var abs;try{abs=new URL(url,location.href)}catch(e){return Promise.reject(e)}
  if(abs.protocol!=='file:')return nativeFetch?nativeFetch.apply(window,arguments):Promise.reject(new TypeError('offline'));
  var key=abs.href.split('#')[0].split('?')[0];
  return new Promise(function(res,rej){
    var s=document.createElement('script');s.src=key+'.js';
    s.onload=function(){s.remove();if(key in __OFF){var d=__OFF[key];delete __OFF[key];res(resp(d))}else rej(new TypeError('offline: no data '+key))};
    s.onerror=function(){s.remove();rej(new TypeError('offline: missing '+key))};
    (document.head||document.documentElement).appendChild(s)});
};
// links to folders: on disk a folder must be opened as folder/index.html; "/x" means the root of this copy
function fix(href){
  var abs;if(/^\//.test(href))abs=new URL(href.slice(1),ROOT);else abs=new URL(href,location.href);
  if(abs.protocol!=='file:')return null;
  if(/\/$/.test(abs.pathname)){abs.pathname+='index.html';return abs.href}
  return /^\//.test(href)?abs.href:null}
document.addEventListener('click',function(ev){
  if(ev.defaultPrevented||ev.button!==0||ev.ctrlKey||ev.metaKey||ev.shiftKey)return;
  var a=ev.target.closest&&ev.target.closest('a[href]');if(!a)return;
  var h=a.getAttribute('href');if(!h||h.charAt(0)==='#'||/^[a-z]+:/i.test(h))return;
  var to=fix(h);if(!to)return;
  if(a.id==='langLink'&&location.hash&&to.indexOf('#')<0)to+=location.hash;
  ev.preventDefault();ev.stopImmediatePropagation();
  if(a.target==='_blank')window.open(to);else location.href=to;
},true);
})();
"""

README = """НАШИ ПУТЕШЕСТВИЯ — КОПИЯ САЙТА ДЛЯ ДИСКА
Сделана {date}.

КАК ОТКРЫТЬ
Дважды щёлкните файл «index.html» в этой папке. Сайт откроется в браузере (Chrome, Edge, Firefox, Safari), интернет не нужен.
  • Наш Израиль — пункт «ИЗРАИЛЬ» вверху (или файл israel/index.html).
  • Английская версия — «EN» вверху.
  • Версия для телевизора — «📺 ТВ» вверху (стрелки, Enter, Esc).

ЧТО РАБОТАЕТ БЕЗ ИНТЕРНЕТА
Все фотографии, слайд-шоу с музыкой, описания поездок, лента времени, лучшие кадры, «Наш Израиль».

ЧТО НУЖДАЕТСЯ В ИНТЕРНЕТЕ
Фильмы (они хранятся на YouTube) и карта. Если интернет есть, они работают как на сайте.

Копию можно переносить целиком на любой диск или компьютер. Не переименовывайте и не переставляйте файлы внутри папки.
Сайт в интернете: https://vmfoberon-star.github.io
"""


def main(src, out):
    if os.path.exists(out): shutil.rmtree(out)
    os.makedirs(out)
    for name in sorted(os.listdir(src)):
        if name in SKIP_TOP: continue
        p = os.path.join(src, name)
        (shutil.copytree if os.path.isdir(p) else shutil.copy2)(p, os.path.join(out, name))
    for s in SKIP_SUB: shutil.rmtree(os.path.join(out, s), ignore_errors=True)
    open(os.path.join(out, 'offline.js'), 'w').write(OFFLINE_JS)
    nj = nh = 0
    for d, _, files in os.walk(out):
        for f in files:
            p = os.path.join(d, f); rel = os.path.relpath(p, out)
            if f.endswith('.json') and not f.endswith('.webmanifest'):
                data = open(p, encoding='utf-8').read(); json.loads(data)
                with open(p + '.js', 'w', encoding='utf-8') as w:
                    w.write('__OFF[document.currentScript.src.replace(/\\.js$/,"")]=' + data + ';\n')
                os.remove(p); nj += 1
            elif f.endswith('.html'):
                h = open(p, encoding='utf-8').read()
                up = '../' * rel.count(os.sep)
                tag = f'<script src="{up}offline.js"></script>\n'
                m = re.search(r'<head[^>]*>\n?', h, re.I)
                h = h[:m.end()] + tag + h[m.end():] if m else tag + h
                open(p, 'w', encoding='utf-8').write(h); nh += 1
    open(os.path.join(out, 'КАК ОТКРЫТЬ.txt'), 'w', encoding='utf-8').write(README.format(date=datetime.date.today().strftime('%d.%m.%Y')))
    print(f'offline copy: {nh} pages, {nj} data files -> {out}')


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
