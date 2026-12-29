#!/usr/bin/env python3
"""Build the bilingual academic website using Python's standard library."""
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
    value = json.loads((ROOT / 'content' / (name + '.json')).read_text(encoding='utf-8'))
    return localized(value) if zh else value

def localized(value):
    if isinstance(value, list):
        return [localized(item) for item in value]
    if isinstance(value, dict):
        fields = {**value, **value.get('zh', {})}
        return {key: localized(item) for key, item in fields.items() if key != 'zh'}
    return value

def fragment(key):
    suffix = '.zh.html' if zh else '.html'
    return Template((ROOT/'templates'/(key + suffix)).read_text(encoding='utf-8'))

def tr(en, cn):
    return cn if zh else en

def page_url(path, chinese):
    return url(('/zh' if chinese else '') + path)


def e(value):
    return escape(str(value), quote=True)

def url(path='/'):
    return BASE + '/' + str(path).lstrip('/')

def link(href, text, css=''):
    destination = href
    if href.startswith('/'):
        destination = url(href) if href.startswith('/assets/') else page_url(href, zh)
    return f'<a href="{e(destination)}"' + (f' class="{css}"' if css else '') + f'>{e(text)}</a>'

NAV = ['', 'team', 'publications', 'resources', 'life', 'contact']
ICONS = {
'github': '<path d="M16 2a14 14 0 0 0-4.4 27.3c.7.1.9-.3.9-.7v-2.7c-3.9.8-4.7-1.7-4.7-1.7-.6-1.6-1.6-2-1.6-2-1.3-.9.1-.9.1-.9 1.4.1 2.1 1.4 2.1 1.4 1.2 2.1 3.2 1.5 4 1.1.1-.9.5-1.5.9-1.9-3.1-.4-6.4-1.6-6.4-7a5.5 5.5 0 0 1 1.5-3.8c-.2-.4-.7-1.8.1-3.8 0 0 1.2-.4 3.9 1.5a13.6 13.6 0 0 1 7.1 0c2.7-1.9 3.9-1.5 3.9-1.5.8 2 .3 3.4.1 3.8a5.5 5.5 0 0 1 1.5 3.8c0 5.4-3.3 6.6-6.4 7 .5.4.9 1.2.9 2.5v4.2c0 .4.2.8 1 .7A14 14 0 0 0 16 2z"/>',
'scholar': '<path d="m1 12 15-9 15 9-15 9zM7 19v8c5 4 13 4 18 0v-8l-9 5z"/>',
'orcid': '<circle cx="16" cy="16" r="14"/><path class="cut" d="M9 12v12M14 12h3a6 6 0 0 1 0 12h-3z"/><circle class="cut" cx="9" cy="8" r="1"/>'
}

def social():
    links = [(key, site[key], label) for key,label in [('scholar','Google Scholar'),('github','GitHub'),('orcid','ORCID')] if site.get(key)]
    result = ''
    for key,href,label in links:
        destination = page_url(href, zh) if href.startswith('/') else href
        result += f'<a href="{e(destination)}" aria-label="{label}" title="{label}"><svg viewBox="0 0 32 32" aria-hidden="true">{ICONS[key]}</svg></a>'
    return '<div class="social">' + result + '</div>'

def paper_buttons(paper):
    labels = {'doi':'DOI', 'pdf':'PDF', 'preprint':'PREPRINT', 'code':'CODE',
              'data':'DATA', 'slides':'SLIDES', 'video':'VIDEO'}
    if paper.get('pdf_kind') == 'publisher':
        labels['pdf'] = tr('Journal PDF', '期刊 PDF')
    if paper.get('pdf_kind') == 'preprint':
        labels['pdf'] = tr('Preprint PDF', '预印本 PDF')
    if paper.get('preprint_pdf'):
        labels.pop('preprint')
        labels['preprint_pdf'] = tr('Preprint PDF', '预印本 PDF')
    return ''.join(link(paper[key], label, 'paper-button')
                   for key,label in labels.items() if paper.get(key))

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
                author_html = ', '.join(author(a) for a in authors[:3]) + f'<span class="author-more">, <button type="button" class="authors-toggle" aria-expanded="false">{tr(f"and {len(authors)-3} more authors", f"另有 {len(authors)-3} 位作者")}</button><span class="extra-authors" hidden>{extra}</span></span>'
            else: author_html = ', '.join(author(a) for a in authors)
            buttons = paper_buttons(p)
            records += f'<article class="paper"><div class="paper-badge"><span>{e(p.get("badge",p["venue"]))}</span></div><div class="paper-body"><h3>{e(p["title"])}</h3><p class="authors">{author_html}</p><p class="citation"><em>{e(p.get("citation",p["venue"]))}</em></p><div class="paper-links">{buttons}</div></div></article>'
        result += f'<section class="paper-year"><h2 class="year">{e(year if year is not None else "In review")}</h2><div class="year-papers">{records}</div></section>'
    return '<div class="publications">' + result + '</div>'

def render_news(items):
    result = ''
    for n in items:
        day = datetime.strptime(n['date'], '%Y-%m-%d')
        date = tr(day.strftime('%b %Y'), f'{day.year}年{day.month}月')
        result += f'<div class="news-row"><time datetime="{e(n["date"])}">{date}</time><div>{e(n["text"])} {link(n["link"],n.get("label","Details")) if n.get("link") else ""}</div></div>'
    return '<div class="news">' + result + '</div>'

def home():
    profile = f'''<aside class="profile"><img class="portrait" src="{url(site['photo'])}" alt="{e(site['name'])}" width="776" height="1034" fetchpriority="high"><div class="profile-details"><p class="role">{e(site['role'])}</p><p class="pi-name">{e(site['name'])}</p><p class="affiliation">{e(site['institute'])}</p>{social()}</div></aside>'''
    bio = ''.join(f'<p>{e(p)}</p>' for p in site['biography'])
    bio = bio.replace(e(site['lab']), link('/research/',site['lab']))
    if site.get('questions'):
        questions = ''.join(f'<li>{e(q)}</li>' for q in site['questions'])
        bio = (f'<p><strong>{e(site["question"])}</strong></p>'
               f'<ol class="research-interests">{questions}</ol>' + bio)
    bio += f'<p class="research-intro">{e(site["research_intro"])}</p>'
    colon = tr(': ', '：')
    details = (f'详情请查看{link("/news/", "最新动态")}，或直接{link("/contact/", "联系我们")}。' if zh
               else f' For more details, please check {link("/news/", "Recent News")} or {link("/contact/", "contact us")}.')
    goals = ''.join(f'<li><strong>{e(g["title"])}</strong>{colon}{e(g["description"])}</li>' for g in research['goals'])
    return f'''<h1 class="profile-title">{name}</h1><article class="about">{profile}<div class="biography">{bio}<ul class="research-interests">{goals}</ul><p class="opening">{e(site['openings'])}{details}</p></div></article><section class="home-section"><h2>{link('/news/',tr('Recent News','最新动态'))}</h2>{render_news(news[:4])}</section><section class="home-section"><h2>{link('/publications/',tr('Selected Publications','代表性论文'))}</h2>{render_papers([p for p in papers if p.get('selected')])}</section>'''

zh = False
application_url = e(next(n['link'] for n in data('news') if n.get('label') == 'Openings'))

def team():
    result = fragment('team-intro').substitute(
        application=application_url)
    groups = list(dict.fromkeys(m['group'] for m in members))
    for group in groups:
        cards = ''
        for m in [m for m in members if m['group'] == group and m.get('published',True)]:
            bio = ''.join(f'<p class="member-bio">{e(p)}</p>' for p in m.get('bio','').split('\n\n') if p)
            summary = f'<div class="member-photo"><img src="{url(m["photo"])}" alt="{e(m["name"])}" loading="lazy" decoding="async"></div><h3>{e(m["name"])}</h3><p class="member-role">{e(m["role"])}</p><p>{e(m["research"])}</p>'
            if m.get('layout') == 'wide' and bio:
                cards += f'<article class="member member-wide"><div>{summary}</div><div class="member-story">{bio}</div></article>'
            else:
                cards += f'<article class="member">{summary}{bio}</article>'
        result += f'<section class="team-section"><h2>{e(group)}</h2><div class="members-grid">{cards}</div></section>'
    return result

def teaching():
    entries=''.join(f'<li><span>{e(x["date"])}:</span> <strong>{e(x["title"])}</strong><div>{e(x["detail"])}</div></li>' for x in academic['teaching'])
    talks=''.join(f'<li><strong>{e(x["title"])}</strong>'+''.join(f'<div>{e(v)}</div>' for v in x['events'])+'</li>' for x in academic['talks'])
    conferences=''.join(f'<li><strong>{e(x["title"])}</strong><div>{e(x["detail"])}</div></li>' for x in academic.get('conferences',[]))
    return f'<section class="academic-section"><h2>{tr("Teaching","课程教学")}</h2><ul class="academic-list">{entries}</ul></section><section class="academic-section"><h2>{tr("Invited Talks","特邀报告")}</h2><ul class="academic-list">{talks}</ul></section><section class="academic-section"><h2>{tr("Selected Conference Presentations","学术会议报告选编")}</h2><ul class="academic-list">{conferences}</ul></section>'

def awards():
    return ''.join(f'<article class="award"><strong>{e(x["title"])}</strong><p>{e(x["detail"])}</p></article>' for x in academic['awards']) or f'<p class="muted">{tr("Updates will be added here.","暂无获奖信息。")}</p>'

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
    result+=f'<h2 class="section-title">{tr("Research Directions","研究方向")}</h2><ul class="directions">'
    for item in research['directions']:
        result+=f'<li><strong>{e(item["title"])}</strong><p>{e(item["description"])}</p></li>'
    return result+'</ul>'

def render_life():
    life = data('life')
    waves = ''.join(
        f'<path d="M0 {60+i*3} C210 {60-i*6} 265 {140-i*5} 480 {65+i} S770 {10+i*12} 970 {65+i*2}"/>'
        for i in range(9)
    )
    intro = f'''<div class="life-intro">
        <p>{e(life["slogan"])}</p>
        <svg aria-hidden="true" viewBox="0 0 970 120" fill="none" stroke="currentColor">{waves}</svg>
    </div>'''
    photos = ''.join(
        f'<figure><a href="{e(url(photo["src"]))}"><img src="{e(url(photo["src"]))}" alt="{e(photo["alt"])}" loading="lazy"></a>'
        f'<figcaption>{e(photo.get("caption", ""))}</figcaption></figure>'
        for photo in life['photos']
    )
    if not photos:
        return intro + f'<p class="life-note">{tr("Photos from our lab events and outings will appear here.","这里将展示课题组的活动照片。")}</p>'
    return intro + f'<div class="life-gallery">{photos}</div>'

def render_openings():
    positions=''.join(f'<li><strong>{e(p["title"])}</strong><p>{e(p["requirement"])}</p></li>' for p in openings['positions'])
    offer=''.join(f'<li>{e(x)}</li>' for x in openings['offer'])
    return f'<p>{e(openings["intro"])}</p><h2 class="section-title">{tr("Open Positions","招聘与招生岗位")}</h2><ul class="position-list">{positions}</ul><h2 class="section-title">{tr("What We Offer","科研条件与发展机会")}</h2><ul>{offer}</ul><h2 class="section-title">{tr("How to Apply","申请方式")}</h2><p>{e(openings["application"])}</p><p>{link("/contact/",tr("Contact us","联系我们"))}</p>'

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
# Only publish PDFs explicitly listed in the publication catalog.
papers = [p for p in data('publications') if p.get('published', True)]
for paper in papers:
    pdf = paper.get('pdf', '')
    if pdf.startswith('/'):
        if not re.fullmatch(r'/assets/papers/[a-z0-9-]+[.]pdf', pdf):
            raise ValueError(f'Invalid paper path: {pdf}')
        source = ROOT/pdf[1:]
        with source.open('rb') as stream:
            if stream.read(5) != b'%PDF-':
                raise ValueError(f'Invalid PDF: {pdf}')
        (dist/'assets'/'papers').mkdir(exist_ok=True)
        shutil.copy2(source, dist/pdf[1:])
for zh in (False, True):
    site = data('site')
    name = e(site['lab'])
    research = data('research')
    members = sorted(data('members'), key=lambda x: x.get('order', 100))
    news = sorted(data('news'), key=lambda n: n['date'], reverse=True)
    academic = data('academic')
    openings = data('openings')
    pages = {
        '': (tr('Home','首页'),home()),
        'team': (tr('Team','团队'),team()),
        'publications': (tr('Publications','论文发表'),render_papers(papers)),
        'teaching': (tr('Teaching & Talks','课程与报告'),teaching()),
        'awards': (tr('Awards','获奖情况'),awards()),
        'service': (tr('Service','学术服务'),service()),
        'research': (tr('Research','研究方向'),render_research()),
        'join': (tr('Openings','加入我们'),render_openings()),
        'news': (tr('News','最新动态'),render_news(news)),
        'resources': (tr('Resources','资源'),fragment('resources').substitute(
            github=e(site['github']), publications=page_url('/publications/',zh), teaching=page_url('/teaching/',zh))),
        'life': (tr('Life','生活'),render_life()),
        'contact': (tr('Contact','联系'),fragment('contact').substitute(
            email=e(site['email']),application=application_url)),
        '404.html': (tr('Page not found','页面未找到'), '<p>'+link('/',tr('Return to the homepage','返回首页'))+'</p>')
    }
    output = dist/'zh' if zh else dist
    for slug,(title,body) in pages.items():
        path = '/404.html' if slug == '404.html' else ('/'+slug+'/' if slug else '/')
        nav = ''.join(f'<a href="{page_url("/"+key+"/" if key else "/",zh)}"'
                      + (' aria-current="page"' if key==slug else '')
                      + f'>{e(pages[key][0])}</a>' for key in NAV)
        text = template.substitute(
            title=name if not slug else e(title)+' · '+name, description=e(site['description']),
            name=name,nav=nav,brand_class='brand home-brand' if not slug else 'brand',
            content=(f'<h1 class="page-title">{e(title)}</h1>' if slug else '')+body,
            css=url('/assets/style.css'), fonts=url('/assets/fonts/fonts.css'),
            js=url('/assets/main.js'), favicon=url('/assets/favicon.svg'),
            home=page_url('/',zh),year=datetime.now().year,institute=e(site['institute']),
            lang=tr('en','zh-CN'),other_lang=tr('zh-CN','en'),switch=tr('中文','EN'),
            other=page_url(path,not zh), english=page_url(path,False), chinese=page_url(path,True),
            skip=tr('Skip to content','跳至正文'),menu=tr('Toggle navigation','展开或收起导航'),
            navigation=tr('Main navigation','主导航'),theme=tr('Choose theme','选择主题'),
            colors=tr('Color theme','主题配色'),auto=tr('Auto','自动'),local=tr('Local time','当地时间'),
            morning=tr('Morning Tide','晨潮'),glass=tr('Sea Glass','浅滩'),moon=tr('Moon Tide','月潮'))
        target = output/path.lstrip('/')
        if path.endswith('/'):
            target = target/'index.html'
        target.parent.mkdir(parents=True,exist_ok=True)
        target.write_text(text, encoding='utf-8')
print(f'Built {len(pages)} pages per language in {dist} (base: {BASE or "/"}).')
