import re
import requests
from bs4 import BeautifulSoup
from datetime import datetime, timezone, timedelta
from urllib.parse import urljoin

AEST = timezone(timedelta(hours=10))

HEADERS = {
    'User-Agent': 'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
}

def fetch_filings(company):
    exchange = company['exchange']
    ticker = company['ticker']
    name = company['name']
    try:
        if ticker == '8371':
            return fetch_taste_gourmet(name)
        elif exchange == 'ASX':
            return fetch_asx(ticker, name)
        elif ticker == '480':
            return fetch_cuatroochenta(name)
        elif ticker == '9552':
            return fetch_quants(name)
        elif ticker == 'FOU':
            return fetch_fountain(name)
        elif ticker == 'APR':
            return fetch_autopartner(name)
        elif ticker == 'BGO':
            return fetch_investegate(ticker, name, 'BGO', 'AIM')
        elif ticker == 'AT':
            return fetch_ashtead(name)
        elif ticker == '3441':
            return fetch_mup(name)
        else:
            return []
    except Exception as e:
        return [{"company": name, "exchange": exchange, "ticker": ticker,
                 "title": f"Fehler beim Laden: {e}", "date": "", "url": "#"}]

def fetch_mup(name):
    url = 'https://m-upholdings.co.jp/ir_financer/news/'
    r = requests.get(url, headers=HEADERS, timeout=15)
    soup = BeautifulSoup(r.text, 'html.parser')
    filings = []
    seen = set()
    for a in soup.find_all('a', href=True):
        href = a['href']
        if '/news/pdf/' not in href:
            continue
        if not href.startswith('http'):
            href = 'https://m-upholdings.co.jp' + href
        if href in seen:
            continue
        seen.add(href)
        title = a.get_text(strip=True)
        if not title:
            title = href.split('/')[-1].replace('.pdf', '')
        # date from filename prefix YYYYMMDD
        m = re.search(r'/(\d{8})_', href)
        if m:
            try:
                dt = datetime.strptime(m.group(1), '%Y%m%d')
                date_str = dt.strftime('%Y-%m-%d')
            except ValueError:
                date_str = ''
        else:
            date_str = ''
        filings.append({
            "company": name,
            "exchange": "TSE",
            "ticker": "3441",
            "title": title,
            "date": date_str,
            "url": href,
        })
    return filings

def fetch_ashtead(name):
    filings = []
    today = datetime.now().strftime('%Y-%m-%d')

    # 1. Documents & presentations page (PDF links, no dates — extract from URL path)
    r = requests.get('https://www.ashtead-technology.com/investors/documents-and-presentations/', headers=HEADERS, timeout=15)
    soup = BeautifulSoup(r.text, 'html.parser')
    seen = set()
    for a in soup.find_all('a', href=True):
        href = a['href']
        if 'wp-content/uploads/' not in href:
            continue
        if href in seen:
            continue
        seen.add(href)
        title = a.get_text(strip=True)
        if not title:
            title = href.split('/')[-1].replace('.pdf', '').replace('-', ' ').replace('_', ' ')
        m = re.search(r'/uploads/(\d{4})/(\d{2})/', href)
        date_str = f"{m.group(1)}-{m.group(2)}-01" if m else today
        filings.append({"company": name, "exchange": "AIM", "ticker": "AT", "title": title, "date": date_str, "url": href})

    # 2. Regulatory news via Investegate
    filings += fetch_investegate('AT', name, 'AT.', 'AIM')
    return filings

def fetch_investegate(ticker, name, investegate_id, exchange):
    url = f'https://www.investegate.co.uk/company/{investegate_id}'
    r = requests.get(url, headers=HEADERS, timeout=15)
    soup = BeautifulSoup(r.text, 'html.parser')
    filings = []
    # find every link to an announcement page
    for a in soup.find_all('a', href=True):
        href = a['href']
        if '/announcement/' not in href:
            continue
        if not href.startswith('http'):
            href = 'https://www.investegate.co.uk' + href
        title = a.get_text(strip=True)
        if not title:
            continue
        # look for a date in the nearest parent container
        date_str = ''
        for parent in [a.parent, a.find_parent('tr'), a.find_parent('li'), a.find_parent('div')]:
            if not parent:
                continue
            text = parent.get_text(' ', strip=True)
            m = re.search(r'(\d{1,2})\s+(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)\s+(\d{4})', text)
            if m:
                try:
                    dt = datetime.strptime(f"{m.group(1)} {m.group(2)} {m.group(3)}", '%d %b %Y')
                    date_str = dt.strftime('%Y-%m-%d')
                    break
                except ValueError:
                    pass
        filings.append({
            "company": name,
            "exchange": exchange,
            "ticker": ticker,
            "title": title,
            "date": date_str,
            "url": href,
        })
    return filings

def fetch_taste_gourmet(name):
    url = 'http://www.tastegourmet.com.hk/announcement.php?locale=en-HK'
    r = requests.get(url, headers=HEADERS, timeout=15)
    soup = BeautifulSoup(r.text, 'html.parser')

    filings = []
    for li in soup.select('ul.announcement li'):
        if 'caption' in li.get('class', []):
            continue
        date_el = li.find('span', class_='date')
        link_el = li.find('a', href=True)
        if not link_el:
            continue
        date = date_el.get_text(strip=True).replace('•', '').strip() if date_el else ''
        title = link_el.get_text(strip=True)
        href = link_el['href']
        if not href.startswith('http'):
            href = 'http://www.tastegourmet.com.hk' + href
        filings.append({
            "company": name,
            "exchange": "HKEX GEM",
            "ticker": "8371",
            "title": title,
            "date": date,
            "url": href,
        })
    return filings

def fetch_autopartner(name):
    filings = []
    seen = set()
    today = datetime.now().strftime('%Y-%m-%d')
    for page_url in ['https://ir.autopartner.com/en/reports', 'https://ir.autopartner.com/en/materials-for-investors/']:
        r = requests.get(page_url, headers=HEADERS, timeout=15)
        soup = BeautifulSoup(r.text, 'html.parser')
        for a in soup.find_all('a', href=True):
            href = a['href']
            if 'wp-content/uploads/' not in href:
                continue
            if not href.startswith('http'):
                href = 'https://autopartner.com' + href
            if href in seen:
                continue
            seen.add(href)
            title = a.get_text(strip=True)
            if not title or title.lower() in ('download', 'pdf'):
                h = a.find_previous(['h2', 'h3', 'h4', 'h5'])
                title = h.get_text(strip=True) if h else href.split('/')[-1].replace('.pdf', '').replace('-', ' ').replace('_', ' ')
            # 1. try DD.MM.YYYY in surrounding row
            date_str = ''
            row = a.find_parent('tr')
            container = row or a.parent
            if container:
                text = container.get_text(' ', strip=True)
                m = re.search(r'(\d{1,2})\.(\d{1,2})\.(\d{4})', text)
                if m:
                    try:
                        dt = datetime.strptime(f"{m.group(1)}.{m.group(2)}.{m.group(3)}", '%d.%m.%Y')
                        date_str = dt.strftime('%Y-%m-%d')
                    except ValueError:
                        pass
            # 2. fallback: extract YYYY/MM from URL path
            if not date_str:
                m = re.search(r'/uploads/(\d{4})/(\d{2})/', href)
                if m:
                    date_str = f"{m.group(1)}-{m.group(2)}-01"
            # 3. last resort: today
            if not date_str:
                date_str = today
            filings.append({
                "company": name,
                "exchange": "WSE",
                "ticker": "APR",
                "title": title,
                "date": date_str,
                "url": href,
            })
    return filings

MONTH_MAP = {
    'january': 1, 'february': 2, 'march': 3, 'april': 4,
    'may': 5, 'june': 6, 'july': 7, 'august': 8,
    'september': 9, 'october': 10, 'november': 11, 'december': 12
}

def parse_date(text):
    if not text:
        return ''
    # YYYY-MM-DD
    m = re.search(r'(\d{4}-\d{2}-\d{2})', text)
    if m:
        return m.group(1)
    # "April 3rd 2026" or "April 3, 2026"
    m = re.search(r'(january|february|march|april|may|june|july|august|september|october|november|december)\s+(\d{1,2})(?:st|nd|rd|th)?,?\s+(\d{4})', text, re.I)
    if m:
        month, day, year = m.group(1).lower(), int(m.group(2)), m.group(3)
        return f"{year}-{MONTH_MAP[month]:02d}-{day:02d}"
    # "15 September 2025" or "15th September 2025"
    m = re.search(r'(\d{1,2})(?:st|nd|rd|th)?\s+(january|february|march|april|may|june|july|august|september|october|november|december)\s+(\d{4})', text, re.I)
    if m:
        day, month, year = int(m.group(1)), m.group(2).lower(), m.group(3)
        return f"{year}-{MONTH_MAP[month]:02d}-{day:02d}"
    # "May 26, 2025"
    m = re.search(r'(january|february|march|april|may|june|july|august|september|october|november|december)\s+(\d{1,2}),\s+(\d{4})', text, re.I)
    if m:
        month, day, year = m.group(1).lower(), int(m.group(2)), m.group(3)
        return f"{year}-{MONTH_MAP[month]:02d}-{day:02d}"
    # just a year "2024"
    m = re.search(r'\b(20\d{2})\b', text)
    if m:
        return f"{m.group(1)}-01-01"
    return ''

def fetch_fountain(name):
    url = 'https://fountain.eu/dk/investors/'
    r = requests.get(url, headers=HEADERS, timeout=15)
    soup = BeautifulSoup(r.text, 'html.parser')

    filings = []
    seen = set()
    for a in soup.find_all('a', href=True):
        href = a['href']
        if 'cdn.sanity.io' not in href:
            continue
        if href in seen:
            continue
        seen.add(href)
        title = a.get_text(strip=True)
        if not title:
            continue
        # try date from title first, then from nearest heading
        date_str = parse_date(title)
        if not date_str:
            for el in [a.find_previous(['h2', 'h3', 'h4', 'h5']), a.parent, a.find_parent('div'), a.find_parent('li')]:
                if el:
                    date_str = parse_date(el.get_text(' ', strip=True))
                    if date_str:
                        break
        filings.append({
            "company": name,
            "exchange": "ENXTBR",
            "ticker": "FOU",
            "title": title,
            "date": date_str,
            "url": href,
        })
    return filings

def fetch_quants(name):
    url = 'https://quants-souken.co.jp/en/ir'
    r = requests.get(url, headers=HEADERS, timeout=15)
    soup = BeautifulSoup(r.text, 'html.parser')

    filings = []
    for li in soup.find_all('li'):
        a = li.find('a', href=True)
        if not a:
            continue
        href = a['href']
        if 'amazonaws.com' not in href and '.pdf' not in href.lower():
            continue
        title = a.get_text(strip=True)
        if not title:
            continue
        text = li.get_text(' ', strip=True)
        date_str = ''
        for part in text.split():
            if len(part) == 10 and part[2] == '/' and part[5] == '/':
                try:
                    dt = datetime.strptime(part, '%m/%d/%Y')
                    date_str = dt.strftime('%Y-%m-%d')
                except ValueError:
                    pass
                break
        filings.append({
            "company": name,
            "exchange": "TSE",
            "ticker": "9552",
            "title": title,
            "date": date_str,
            "url": href,
        })
    return filings

def fetch_cuatroochenta(name):
    url = 'https://cuatroochenta.com/en/investors/'
    r = requests.get(url, headers=HEADERS, timeout=15)
    soup = BeautifulSoup(r.text, 'html.parser')

    filings = []
    for a in soup.find_all('a', href=True):
        href = a['href']
        if 'bolsasymercados.es' not in href and 'bmegrowth.es' not in href:
            continue
        title = a.get_text(strip=True)
        if not title:
            continue
        # date is in the parent/sibling text, format DD/MM/YYYY
        parent_text = a.parent.get_text(' ', strip=True) if a.parent else ''
        date_str = ''
        for part in parent_text.split():
            if len(part) == 10 and part[2] == '/' and part[5] == '/':
                try:
                    dt = datetime.strptime(part, '%d/%m/%Y')
                    date_str = dt.strftime('%Y-%m-%d')
                except ValueError:
                    pass
                break
        filings.append({
            "company": name,
            "exchange": "BME",
            "ticker": "480",
            "title": title,
            "date": date_str,
            "url": href,
        })
    return filings

def fetch_asx(ticker, name):
    url = f'https://asx.api.markitdigital.com/asx-research/1.0/companies/{ticker}/announcements?count=30'
    r = requests.get(url, headers=HEADERS, timeout=10)
    r.raise_for_status()
    items = r.json().get('data', {}).get('items', [])
    filings = []
    for item in items:
        doc_key = item.get('documentKey', '')
        title = item.get('headline') or item.get('announcementType', '')
        raw_date = item.get('date', '')
        if raw_date:
            dt_utc = datetime.fromisoformat(raw_date.replace('Z', '+00:00'))
            dt_aest = dt_utc.astimezone(AEST)
            date_str = dt_aest.strftime('%Y-%m-%d')
            date_compact = dt_aest.strftime('%Y%m%d')
        else:
            date_str = ''
            date_compact = ''
        pdf_url = f"https://www.asx.com.au/markets/company/{ticker}"
        filings.append({
            "company": name,
            "exchange": "ASX",
            "ticker": ticker,
            "title": title,
            "date": date_str,
            "url": pdf_url,
        })
    return filings

def _find_date_near(tag):
    DATE_PATTERNS = [
        (r'(\d{4})-(\d{2})-(\d{2})', '%Y-%m-%d'),
        (r'(\d{2})\.(\d{2})\.(\d{4})', '%d.%m.%Y'),
        (r'(\d{1,2})/(\d{1,2})/(\d{4})', '%d/%m/%Y'),
        (r'(\d{8})', '%Y%m%d'),
    ]
    MONTHS = r'(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec|January|February|March|April|June|July|August|September|October|November|December)'
    for parent in [tag.parent, tag.find_parent('tr'), tag.find_parent('li'), tag.find_parent('div')]:
        if not parent:
            continue
        text = parent.get_text(' ', strip=True)
        m = re.search(rf'(\d{{1,2}})\s+{MONTHS}\s+(\d{{4}})', text)
        if m:
            try:
                return datetime.strptime(f"{m.group(1)} {m.group(2)[:3]} {m.group(3)}", '%d %b %Y').strftime('%Y-%m-%d')
            except ValueError:
                pass
        m = re.search(rf'{MONTHS}\s+(\d{{1,2}}),?\s+(\d{{4}})', text)
        if m:
            try:
                return datetime.strptime(f"{m.group(1)[:3]} {m.group(2)} {m.group(3)}", '%b %d %Y').strftime('%Y-%m-%d')
            except ValueError:
                pass
        for pattern, fmt in DATE_PATTERNS:
            m = re.search(pattern, text)
            if m:
                try:
                    return datetime.strptime(m.group(0), fmt).strftime('%Y-%m-%d')
                except ValueError:
                    pass
    return ''

def fetch_sgx_infotech_api(name, ticker):
    """Uses Info-Tech's internal CRM API that pulls from SGX."""
    try:
        r = requests.post(
            'https://infocrmservice.azurewebsites.net/api/SGXAnnouncement/GetSGXAnnouncementData',
            headers={'Content-Type': 'application/json', 'Referer': 'https://www.info-tech.com.sg/'},
            json={}, timeout=15
        )
        data = r.json()
    except Exception:
        return []
    filings = []
    for item in data:
        fname = item.get('FileName', '')
        ann_id = fname.split('_')[-1] if '_' in fname else ''
        url = f'https://links.sgx.com/1.0.0/corporate-announcements/{ann_id}' if ann_id else '#'
        raw_dt = item.get('BroadcastDateTime', '')
        try:
            date_str = datetime.strptime(raw_dt[:10], '%Y-%m-%d').strftime('%Y-%m-%d')
        except Exception:
            date_str = ''
        title = item.get('AnnouncementSubTitle') or item.get('AnnouncementTitle') or '—'
        filings.append({
            "company": name, "exchange": "SGX", "ticker": ticker,
            "title": title, "date": date_str, "url": url,
        })
    return filings

def _fetch_html_with_browser(url):
    try:
        from playwright.sync_api import sync_playwright
        with sync_playwright() as p:
            browser = p.chromium.launch(args=['--no-sandbox', '--disable-dev-shm-usage'])
            page = browser.new_page()
            page.goto(url, timeout=30000, wait_until='networkidle')
            html = page.content()
            browser.close()
        return html
    except Exception:
        return ''

def _parse_filings_from_html(name, url, ticker, html):
    soup = BeautifulSoup(html, 'html.parser')
    filings = []
    seen = set()
    SKIP = ('twitter.com', 'facebook.com', 'linkedin.com', 'instagram.com',
            'youtube.com', 'mailto:', 'tel:', 'javascript:')
    for a in soup.find_all('a', href=True):
        href = a['href']
        if any(s in href for s in SKIP) or href.strip() == '#':
            continue
        href = urljoin(url, href)
        if href in seen:
            continue
        is_pdf = href.lower().endswith('.pdf')
        looks_like_filing = any(kw in href.lower() for kw in [
            '/news/', '/announcement', '/filing', '/disclosure', '/ir/',
            '/investor', '/release', '/regulatory', '/pdf/', '/document'])
        if not (is_pdf or looks_like_filing):
            continue
        seen.add(href)
        title = a.get_text(strip=True)
        if not title or len(title) < 4:
            title = href.split('/')[-1].replace('.pdf', '').replace('-', ' ').replace('_', ' ')
        date_str = _find_date_near(a)
        if not date_str:
            m = re.search(r'/(\d{8})[_\-]', href)
            if m:
                try: date_str = datetime.strptime(m.group(1), '%Y%m%d').strftime('%Y-%m-%d')
                except ValueError: pass
        if not date_str:
            m = re.search(r'/(\d{4})/(\d{2})/', href)
            if m: date_str = f"{m.group(1)}-{m.group(2)}-01"
        filings.append({"company": name, "exchange": "—", "ticker": ticker,
                        "title": title, "date": date_str, "url": href})
    filings.sort(key=lambda x: x.get('date', '') or '', reverse=True)
    return filings[:40]

def fetch_generic(name, url, ticker='WL'):
    # Known special cases detected by URL
    if 'info-tech.com.sg' in url:
        return fetch_sgx_infotech_api(name, ticker)

    # Try fast path first
    try:
        r = requests.get(url, headers=HEADERS, timeout=15)
        filings = _parse_filings_from_html(name, url, ticker, r.text)
    except Exception:
        filings = []

    # If too few results, the page is probably JS-rendered — use headless browser
    if len(filings) < 3:
        html = _fetch_html_with_browser(url)
        if html:
            filings = _parse_filings_from_html(name, url, ticker, html)

    return filings

