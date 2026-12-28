import json, time, threading
from urllib.parse import urlsplit
import requests
from bs4 import BeautifulSoup

ROOT = 'https://www.metal-archives.com'
class ArchiveHTTPError(ValueError):
    pass

cache = {}
lock = threading.Lock()

def get(path, params=None):
    key = (path, str(params))
    with lock:
        if key in cache and time.time()-cache[key][0]<3600:
            return cache[key][1]
        r = requests.get(ROOT+path, params=params, timeout=15, allow_redirects=False)
        if r.is_redirect or r.status_code != 200:
            raise ArchiveHTTPError(r.status_code)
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
