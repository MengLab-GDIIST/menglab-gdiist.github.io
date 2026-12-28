#!/usr/bin/env python3
"""Build the English academic website using Python's standard library."""
from pathlib import Path
from html import escape
from string import Template
from datetime import datetime
import argparse
import json
import re
import shutil
import time

ROOT = Path(__file__).resolve().parents[1]
parser = argparse.ArgumentParser()
parser.add_argument('--base', default='', help='GitHub Pages repository path, e.g. /lab')
args = parser.parse_args()
BASE = '/' + args.base.strip('/') if args.base.strip('/') else ''
if any(x in BASE for x in ['..', '?', '#', '://']):
    raise SystemExit('Use a path such as /lab for --base.')

def data(name):
    return json.loads((ROOT / 'content' / (name + '.json')).read_text())

def e(value):
    return escape(str(value), quote=True)

def url(path='/'):
    return BASE + '/' + str(path).lstrip('/')

def link(href, text, css=''):
    destination = url(href) if href.startswith('/') else href
    return f'<a href="{e(destination)}"' + (f' class="{css}"' if css else '') + f'>{e(text)}</a>'

site = data('site')
research = data('research')
members = sorted(data('members'), key=lambda x: x.get('order', 100))
papers = [p for p in data('publications') if p.get('published', True)]
news = sorted(data('news'), key=lambda n: n['date'], reverse=True)
academic = data('academic')
openings = data('openings')
NAV = [('','About'), ('team','Team'), ('publications','Publications'), ('teaching','Teaching & Talks'), ('awards','Awards'), ('service','Service')]
ICONS = {
'email': '<path d="M3 5h26v22H3z"/><path class="cut" d="m4 7 12 10L28 7"/>',
'github': '<path d="M16 2a14 14 0 0 0-4.4 27.3c.7.1.9-.3.9-.7v-2.7c-3.9.8-4.7-1.7-4.7-1.7-.6-1.6-1.6-2-1.6-2-1.3-.9.1-.9.1-.9 1.4.1 2.1 1.4 2.1 1.4 1.2 2.1 3.2 1.5 4 1.1.1-.9.5-1.5.9-1.9-3.1-.4-6.4-1.6-6.4-7a5.5 5.5 0 0 1 1.5-3.8c-.2-.4-.7-1.8.1-3.8 0 0 1.2-.4 3.9 1.5a13.6 13.6 0 0 1 7.1 0c2.7-1.9 3.9-1.5 3.9-1.5.8 2 .3 3.4.1 3.8a5.5 5.5 0 0 1 1.5 3.8c0 5.4-3.3 6.6-6.4 7 .5.4.9 1.2.9 2.5v4.2c0 .4.2.8 1 .7A14 14 0 0 0 16 2z"/>',
'scholar': '<path d="m1 12 15-9 15 9-15 9zM7 19v8c5 4 13 4 18 0v-8l-9 5z"/>',
'orcid': '<circle cx="16" cy="16" r="14"/><path class="cut" d="M9 12v12M14 12h3a6 6 0 0 1 0 12h-3z"/><circle class="cut" cx="9" cy="8" r="1"/>'
}

def social():
    links = [('email', 'mailto:' + site['email'], 'Email')]
    links += [(key, site[key], label) for key,label in [('scholar','Google Scholar'),('github','GitHub'),('orcid','ORCID')] if site.get(key)]
    result = ''
    for key,href,label in links:
        destination = url(href) if href.startswith('/') else href
        result += f'<a href="{e(destination)}" aria-label="{label}" title="{label}"><svg viewBox="0 0 32 32" aria-hidden="true">{ICONS[key]}</svg></a>'
    return '<div class="social">' + result + '</div>'

def render_papers(items):
    years = sorted({p['year'] for p in items if p['year'] is not None}, reverse=True)
    if any(p['year'] is None for p in items): years.append(None)
    result = ''
    for year in years:
        records = ''
        for p in [p for p in items if p['year'] == year]:
            def author(a): return f'<strong>{e(a)}</strong>' if 'Meng JH' in a else e(a)
            authors = p['authors']
            if len(authors) > 3:
                extra = ', '.join(author(a) for a in authors[3:])
                author_html = ', '.join(author(a) for a in authors[:3]) + f'<span class="author-more">, <button type="button" class="authors-toggle" aria-expanded="false">and {len(authors)-3} more authors</button><span class="extra-authors" hidden>{extra}</span></span>'
            else: author_html = ', '.join(author(a) for a in authors)
            buttons = ''.join(link(p[key], label, 'paper-button') for key,label in [('doi','DOI'),('pdf','PDF'),('preprint','PREPRINT'),('code','CODE'),('data','DATA'),('slides','SLIDES'),('video','VIDEO')] if p.get(key))
            records += f'<article class="paper"><div class="paper-badge"><span>{e(p.get("badge",p["venue"]))}</span></div><div class="paper-body"><h3>{e(p["title"])}</h3><p class="authors">{author_html}</p><p class="citation"><em>{e(p.get("citation",p["venue"]))}</em></p><div class="paper-links">{buttons}</div></div></article>'
        result += f'<section class="paper-year"><h2 class="year">{e(year if year is not None else "In review")}</h2><div class="year-papers">{records}</div></section>'
    return '<div class="publications">' + result + '</div>'

def render_news(items):
    result = ''
    for n in items:
        date = datetime.strptime(n['date'], '%Y-%m-%d').strftime('%b %Y')
        result += f'<div class="news-row"><time datetime="{e(n["date"])}">{date}</time><div>{e(n["text"])} {link(n["link"],n.get("label","Details")) if n.get("link") else ""}</div></div>'
    return '<div class="news">' + result + '</div>'

name = f'<strong>{e(site["first_name"])}</strong> {e(site["last_name"])}'
profile = f'''<aside class="profile"><img class="portrait" src="{url(site['photo'])}" alt="{e(site['name'])}" width="776" height="1034" fetchpriority="high"><div class="profile-details"><p class="role">{e(site['role'])}</p><p class="affiliation">{e(site['institute'])}</p><p class="address">Email: <a href="mailto:{e(site['email'])}">{e(site['email'])}</a><br>Office: {e(site['office'])}</p>{social()}</div></aside>'''

def home():
    bio = ''.join(f'<p>{e(p)}</p>' for p in site['biography'])
    bio = bio.replace(e(site['lab']), link('/research/',site['lab']))
    bio = bio.replace('understanding how the brain computes predictions and prediction errors', '<strong>understanding how the brain computes predictions and prediction errors</strong>')
    goals = ''.join(f'<li><strong>{e(g["title"])}:</strong> {e(g["description"])}</li>' for g in research['goals'])
    return f'''<h1 class="profile-title">{name}</h1><article class="about">{profile}<div class="biography">{bio}<ul class="research-interests">{goals}</ul><p class="opening">{e(site['openings'])} See {link('/join/','openings')} for details. Please {link('mailto:'+site['email'],'email me')} your CV and research interests.</p></div></article><section class="home-section"><h2>{link('/news/','Recent News')}</h2>{render_news(news[:4])}</section><section class="home-section"><h2>{link('/publications/','Selected Publications')}</h2>{render_papers([p for p in papers if p.get('selected')])}</section>'''

def team():
    result = f'<p>{e(site["openings"])} See {link("/join/","openings")} for more details. Please {link("mailto:"+site["email"],"email me")} your CV if you are interested.</p><p>I lead the {link("/research/",site["lab"])} at GIIST. I am fortunate to work with the following members:</p>'
    groups = list(dict.fromkeys(m['group'] for m in members))
    for group in groups:
        cards = ''
        for m in [m for m in members if m['group'] == group and m.get('published',True)]:
            bio = f'<p class="member-bio">{e(m["bio"])}</p>' if m.get('bio') else ''
            cards += f'<article class="member"><div class="member-photo"><img src="{url(m["photo"])}" alt="{e(m["name"])}" loading="lazy" decoding="async"></div><h3>{e(m["name"])}</h3><p class="member-role">{e(m["role"])}</p><p>{e(m["research"])}</p>{bio}</article>'
        result += f'<section class="team-section"><h2>{e(group)}</h2><div class="members-grid">{cards}</div></section>'
    return result

def teaching():
    entries=''.join(f'<li><span>{e(x["date"])}:</span> <strong>{e(x["title"])}</strong><div>{e(x["detail"])}</div></li>' for x in academic['teaching'])
    talks=''.join(f'<li><strong>{e(x["title"])}</strong>'+''.join(f'<div>{e(v)}</div>' for v in x['events'])+'</li>' for x in academic['talks'])
    conferences=''.join(f'<li><strong>{e(x["title"])}</strong><div>{e(x["detail"])}</div></li>' for x in academic.get('conferences',[]))
    return f'<section class="academic-section"><h2>Teaching</h2><ul class="academic-list">{entries}</ul></section><section class="academic-section"><h2>Invited Talks</h2><ul class="academic-list">{talks}</ul></section><section class="academic-section"><h2>Selected Conference Presentations</h2><ul class="academic-list">{conferences}</ul></section>'

def awards():
    return ''.join(f'<article class="award"><strong>{e(x["title"])}</strong><p>{e(x["detail"])}</p></article>' for x in academic['awards']) or '<p class="muted">Updates will be added here.</p>'

def service():
    result=''
    for section in academic['service']:
        items=''.join(f'<li>{e(x)}</li>' for x in section['items'])
        result+=f'<section class="academic-section"><h2>{e(section["title"])}</h2><ul>{items}</ul></section>'
    return result

def render_research():
    result=f'<p>{e(research["mission"])}</p>'
    for section in research['sections']:
        result+=f'<section class="research-section"><h2>{e(section["title"])}</h2><p>{e(section["description"])}</p><img class="research-image" src="{url(section["image"])}" alt="{e(section["title"])}" loading="lazy"></section>'
    result+='<h2 class="section-title">Research Directions</h2><ul class="directions">'
    for item in research['directions']:
        result+=f'<li><strong>{e(item["title"])}</strong><p>{e(item["description"])}</p></li>'
    return result+'</ul>'

def render_openings():
    positions=''.join(f'<li><strong>{e(p["title"])}</strong><p>{e(p["requirement"])}</p></li>' for p in openings['positions'])
    offer=''.join(f'<li>{e(x)}</li>' for x in openings['offer'])
    return f'<p>{e(openings["intro"])}</p><h2 class="section-title">Open Positions</h2><ul class="position-list">{positions}</ul><h2 class="section-title">What We Offer</h2><ul>{offer}</ul><h2 class="section-title">How to Apply</h2><p>{e(openings["application"])}</p><p>Email: {link("mailto:"+site["email"],site["email"])}</p>'

pages = {'':('About',home()),'team':('Team',team()),'publications':('Publications',render_papers(papers)),'teaching':('Teaching & Talks',teaching()),'awards':('Awards',awards()),'service':('Service',service()),'research':('Research',render_research()),'join':('Openings',render_openings()),'news':('News',render_news(news))}
template=Template((ROOT/'templates'/'base.html').read_text())
dist=ROOT/'dist'
for attempt in range(10):
    if not dist.exists():
        break
    try:
        shutil.rmtree(dist)
        break
    except PermissionError as exc:
        if getattr(exc, 'winerror', None) != 32 or attempt == 9:
            raise
        time.sleep(0.5)
(dist/'assets').mkdir(parents=True)
# Only publish site resources, never private files or unused photo drafts.
for filename in ('favicon.svg', 'style.css', 'main.js'):
    shutil.copy2(ROOT/'assets'/filename, dist/'assets'/filename)
shutil.copytree(ROOT/'assets'/'fonts', dist/'assets'/'fonts')
for source in (ROOT/'content').glob('*.json'):
    for path in re.findall(r'"/(assets/images/[^"]+)"', source.read_text()):
        if '..' in Path(path).parts:
            raise ValueError(path)
        (dist/path).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(ROOT/path, dist/path)
for slug,(title,body) in pages.items():
    nav=''.join(f'<a href="{url("/"+path+"/" if path else "/")}"'+(' aria-current="page"' if slug==path else '')+f'>{e(label)}</a>' for path,label in NAV)
    text=template.substitute(title=e(site['name'] if not slug else title+' · '+site['name']),description=e(site['description']),name=name,display_name=e(site['name']),nav=nav,brand_class='brand home-brand' if not slug else 'brand',content=(f'<h1 class="page-title">{e(title)}</h1>' if slug else '')+body,css=url('/assets/style.css'),fonts=url('/assets/fonts/fonts.css'),js=url('/assets/main.js'),home=url('/'),favicon=url('/assets/favicon.svg'),year=datetime.now().year,footer=e(site['footer']),institute=e(site['institute']),research=url('/research/'),openings=url('/join/'))
    folder=dist/slug;folder.mkdir(parents=True,exist_ok=True);(folder/'index.html').write_text(text)
(dist/'404.html').write_text(template.substitute(title='Page not found',description=e(site['description']),name=name,display_name=e(site['name']),nav='',brand_class='brand',content=f'<h1>Page not found</h1><p>{link("/","Return to the homepage")}</p>',css=url('/assets/style.css'),fonts=url('/assets/fonts/fonts.css'),js=url('/assets/main.js'),home=url('/'),favicon=url('/assets/favicon.svg'),year=datetime.now().year,footer=e(site['footer']),institute=e(site['institute']),research=url('/research/'),openings=url('/join/')))
print(f'Built {len(pages)} English pages in {dist} (base: {BASE or "/"}).')
