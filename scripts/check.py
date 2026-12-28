#!/usr/bin/env python3
"""Check the built site's links, local assets, and language pairs."""
from pathlib import Path
from html.parser import HTMLParser
from urllib.parse import unquote, urlsplit
import argparse
import re

ROOT = Path(__file__).resolve().parents[1] / 'dist'
parser = argparse.ArgumentParser()
parser.add_argument('--base', default='')
args = parser.parse_args()
base = '/' + args.base.strip('/') if args.base.strip('/') else ''
errors=[]
count=0

class Page(HTMLParser):
    def __init__(self):
        super().__init__(); self.links=[]; self.text=[]; self.hidden=0; self.lang=None; self.switch=None; self.local=[]
    def handle_starttag(self, tag, attrs):
        attrs=dict(attrs)
        if tag in ('script','style'): self.hidden+=1
        if tag=='html': self.lang=attrs.get('lang')
        if tag=='a':
            if attrs.get('class') == 'language-switch':
                self.switch=attrs.get('href')
            elif attrs.get('href','').startswith('/'):
                self.local.append(attrs['href'])
        for attr in ('src','href'):
            if attr in attrs: self.links.append(attrs[attr])
    def handle_endtag(self,tag):
        if tag in ('script','style'): self.hidden=max(0,self.hidden-1)
    def handle_data(self,value):
        if not self.hidden: self.text.append(value)

pages=list(ROOT.rglob('*.html'))
for file in pages:
    parsed=Page(); parsed.feed(file.read_text())
    rel=file.relative_to(ROOT).as_posix()
    zh=rel.startswith('zh/')
    path=rel.removeprefix('zh/').removesuffix('index.html')
    other=base+'/'+('' if zh else 'zh/')+path
    if parsed.lang != ('zh-CN' if zh else 'en') or parsed.switch != other:
        errors.append(f'{rel}: invalid language or missing switch to {other}')
    for href in parsed.local:
        if href.startswith(base+'/assets/'): continue
        if href.startswith(base+'/zh/') != zh:
            errors.append(f'{rel}: unexpected language change at {href}')
    for value in parsed.links:
        parts=urlsplit(value)
        if parts.scheme or parts.netloc or not parts.path: continue
        local=unquote(parts.path)
        if local.startswith('/'):
            if base and not local.startswith(base+'/'):
                errors.append(f'{file.name}: missing base in {value}');continue
            target=ROOT/local[len(base):].lstrip('/')
        else: target=file.parent/local
        if local.endswith('/'): target=target/'index.html'
        if not target.is_file(): errors.append(f'{file.relative_to(ROOT)}: missing {value}')
        count+=1
    text=' '.join(parsed.text)
    if zh:
        if not re.search(r'[一-鿿]',text): errors.append(f'{rel}: missing Chinese text')
    else:
        text=text.replace('中文','')
    if file in (ROOT/'index.html', ROOT/'team/index.html'):
        text = text.replace('John Hongyu Meng (孟洪宇)', '')
    if file == ROOT/'team/index.html':
        text = text.replace('Taiyuan (太原)', '').replace('Hengqin (横琴)', '')
    if not zh and re.search(r'[\u4e00-\u9fff]',text): errors.append(f'{file}: Chinese visible text')
    if re.search(r'Member \d\d|example\.edu|placeholder',text): errors.append(f'{file}: placeholder visible')
for file in (ROOT/'assets').rglob('*.css'):
    for value in re.findall(r'url\([\'"]?([^\)\'\"]+)',file.read_text()):
        if value.startswith(('http:','https:','data:')):continue
        if not (file.parent/unquote(value)).is_file(): errors.append(f'{file}: missing font/image {value}')
        count+=1
if errors:
    raise SystemExit('\n'.join(errors))
print(f'PASS: {len(pages)} HTML pages, {count} local references, English and Chinese routes verified, no placeholder members.')
