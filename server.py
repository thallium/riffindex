import json, re, os, time, threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlsplit, parse_qs
from pathlib import Path
import requests
from bs4 import BeautifulSoup

ROOT = 'https://www.metal-archives.com'
cache = {}
lock = threading.Lock()

def get(path, params=None):
    key = (path, str(params))
    with lock:
        if key in cache and time.time()-cache[key][0]<3600:
            return cache[key][1]
        r = requests.get(ROOT+path, params=params, timeout=15, allow_redirects=False)
        if r.is_redirect or r.status_code != 200:
            raise ValueError(r.status_code)
        data = r.content.decode('utf-8','replace')
        if len(cache)>=100:
            cache.pop(next(iter(cache)))
        cache[key] = time.time(), data
        return data

def soup(data):
    return BeautifulSoup(data,'html.parser')

def txt(el):
    return ' '.join(el.get_text(' ',strip=True).split()) if el else ''

def link(el):
    return urlsplit(el['href']).path if el else ''

def search(query):
    rows=json.loads(get('/search/ajax-band-search/',{'field':'name','query':query}))['aaData']
    results=[]
    for row in rows:
        a=soup(row[0]).a
        if a:
            results.append([link(a),txt(a),txt(soup(row[1])),txt(soup(row[2]))])
    return results

def details(path):
    band=path.startswith('/bands/')
    doc=soup(get(path))
    info=doc.select_one('#band_info' if band else '#album_info')
    if not info or not info.h1:
        raise ValueError('Missing information')
    photo=doc.select_one('#photo img' if band else '#cover img')
    img=photo['src'] if photo else ''
    data=dict(name=txt(info.h1),photo=img if img.startswith(ROOT+'/images/') else '',
              facts={txt(dt).rstrip(':'):txt(dt.find_next_sibling('dd')) for dt in info.select('dl dt')})
    if band:
        data['members']={}
        for group in ('current','past','live','all'):
            data['members'][group]=[[txt(c) for c in tr.select('td')[:2]]
                for tr in doc.select('#band_tab_members_'+group+' tr.lineupRow')]
        data['albums']=None
        try:
            rows=soup(get('/band/discography/id/'+path.split('/')[-1]+'/tab/all'))
            if rows.select_one('table'):
                data['albums']=[[link(tr.a),*[txt(c) for c in tr.select('td')[:4]]]
                                for tr in rows.select('tbody tr') if tr.a and len(tr.select('td'))>=4]
        except (ValueError, requests.RequestException):
            pass
    else:
        data.update(band=txt(info.h2),back=link(info.select_one('h2 a')),
            tracks=[[txt(c) for c in tr.select('td')[:3]]
                    for tr in doc.select('.table_lyrics tr:has(td.wrapWords)')],
            lineup=[[txt(c) for c in tr.select('td')[:2]] for tr in doc.select('#album_members_lineup tr.lineupRow')])
    return data

class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        u=urlsplit(self.path)
        if u.path=='/':
            body=Path(__file__).with_name('index.html').read_bytes()
            mime='text/html'
        elif u.path=='/api':
            args=parse_qs(u.query)
            q=args.get('q',[''])[0].strip()
            p=args.get('p',[''])[0]
            try:
                if 1<=len(q)<=100:
                    result=search(q)
                elif len(p)<800 and re.fullmatch(r'/(bands/[^/?#]+|albums/[^/?#]+/[^/?#]+)/[0-9]+',p):
                    result=details(p)
                else:
                    return self.send_error(400)
                body=json.dumps(result).encode()
                mime='application/json'
            except Exception as error:
                self.log_error('%s',error)
                return self.send_error(502)
        else:
            return self.send_error(404)
        self.send_response(200)
        self.send_header('Content-Type',mime+'; charset=utf-8')
        self.send_header('Content-Length',str(len(body)))
        self.end_headers()
        self.wfile.write(body)

if __name__=='__main__':
    ThreadingHTTPServer((os.getenv('HOST','127.0.0.1'),8080),Handler).serve_forever()
