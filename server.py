import logging
import json, time, threading
from urllib.parse import urlencode, urlsplit
from bs4 import BeautifulSoup
from patchright.sync_api import Error as BrowserError, sync_playwright

ROOT = 'https://www.metal-archives.com'
TIMEOUT_MS = 15000

class ArchiveHTTPError(ValueError):
    """Keep only bounded diagnostics, never upstream HTML or credentials."""

    def __init__(self, status, headers, body, path):
        super().__init__(status)
        headers = {k.lower(): v for k, v in headers.items()}
        sample = body[:16384].lower()
        endpoint = {'bands': 'band', 'albums': 'album', 'search': 'search',
                    'band': 'discography'}.get(path.split('/')[1], 'other')
        challenge = headers.get('cf-mitigated', '').lower() == 'challenge'
        if challenge:
            reason = 'Cloudflare browser challenge'
        elif status == 429:
            reason = 'Rate limited'
        elif status == 403 and b'you have been blocked' in sample:
            reason = 'Block page returned'
        elif status == 403:
            reason = 'Access denied, cause unspecified'
        elif 300 <= status < 400:
            reason = 'Unexpected redirect'
        else:
            reason = 'Upstream HTTP error'
        self.diagnostics = {
            'endpoint': endpoint,
            'status': status,
            'reason': reason,
            'cloudflare_challenge': challenge,
            'retry_after_present': 'retry-after' in headers,
            'html': 'text/html' in headers.get('content-type', '').lower(),
        }
        logging.getLogger(__name__).warning('Archive response %s', self.diagnostics)


cache = {}
lock = threading.Lock()

def _response_headers(response):
    try:
        headers = response.all_headers()
    except BrowserError:
        headers = response.headers
    return {k.lower(): v for k, v in headers.items()}

def _first_redirect_response(response):
    req = getattr(response, 'request', None)
    earliest = None
    while req is not None and getattr(req, 'redirected_from', None) is not None:
        req = req.redirected_from
        earliest = req
    return earliest.response() if earliest is not None else None

def _fetch(url, path):
    # Launch and close per cache miss inside the lock because Patchright's sync API is thread-affine.
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(headless=True)
        try:
            page = browser.new_page()
            page.set_default_timeout(TIMEOUT_MS)
            response = page.goto(url, wait_until='commit', timeout=TIMEOUT_MS)
            if response is None:
                raise BrowserError('No HTTP response received')
            redirect = _first_redirect_response(response)
            if redirect is not None:
                raise ArchiveHTTPError(redirect.status, _response_headers(redirect), b'', path)
            status = response.status
            headers = _response_headers(response)
            if 300 <= status < 400:
                raise ArchiveHTTPError(status, headers, b'', path)
            try:
                body = response.body()
            except BrowserError:
                if status == 200:
                    raise
                body = b''
            if status != 200:
                raise ArchiveHTTPError(status, headers, body, path)
            return body
        finally:
            browser.close()

def get(path, params=None):
    key = (path, str(params))
    with lock:
        if key in cache and time.time()-cache[key][0]<3600:
            return cache[key][1]
        url = ROOT + path
        if params:
            url = f'{url}?{urlencode(params)}'
        data = _fetch(url, path).decode('utf-8','replace')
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

def comment_text(comment):
    for control in comment.select('a, button'):
        if txt(control).lower().rstrip('.…') in ('read more', 'read less'):
            control.decompose()
    for br in comment.select('br'):
        br.replace_with('\n')
    for paragraph in comment.select('p'):
        paragraph.insert_after('\n\n')
    return '\n'.join(' '.join(line.split()) for line in comment.get_text().splitlines()).strip()

def full_comment(path):
    doc = soup(get('/band/read-more/id/' + path.split('/')[-1]))
    comment = doc.select_one('#band_comment, .band_comment')
    if not comment and doc.head:
        raise ValueError('Expected a comment fragment')
    text = comment_text(comment or doc)
    if not text:
        raise ValueError('Empty comment')
    return text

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
        comment = doc.select_one('#band_comment, .band_comment')
        data['has_more'] = bool(comment and any(
            txt(a).lower().rstrip('.…') == 'read more' for a in comment.select('a, button')))
        data['band_comment'] = comment_text(comment) if comment else ''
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
        except (ValueError, BrowserError):
            pass
    else:
        data.update(band=txt(info.h2),back=link(info.select_one('h2 a')),
            tracks=[[txt(c) for c in tr.select('td')[:3]]
                    for tr in doc.select('.table_lyrics tr:has(td.wrapWords)')],
            lineup=[[txt(c) for c in tr.select('td')[:2]] for tr in doc.select('#album_members_lineup tr.lineupRow')])
    return data
