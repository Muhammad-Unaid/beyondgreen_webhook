import requests
from bs4 import BeautifulSoup
from urllib.parse import urljoin, urlparse, urlunparse
import re
from .models import PageContent

HEADERS = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"}

def clean_url(url):
    """Normalize URL: remove duplicate slashes in path, ensure trailing slash."""
    parsed = urlparse(url)
    cleaned_path = re.sub(r'/{2,}', '/', parsed.path)
    if not cleaned_path.endswith('/'):
        cleaned_path = cleaned_path + '/'
    return urlunparse((parsed.scheme, parsed.netloc, cleaned_path, '', '', ''))

def scrape_and_sync(domain):
    results = []
    visited = set()

    try:
        print(f"Scraping: {domain}")   # ✅ yahan pehle page ke liye
        resp = requests.get(domain, headers=HEADERS, timeout=10, verify=False)
        resp.raise_for_status()
        soup = BeautifulSoup(resp.text, "html.parser")

        # Extract text content
        page_text = " ".join(soup.stripped_strings)

        # Save/update in DB
        obj, created = PageContent.objects.update_or_create(
            url=domain,
            defaults={"content": page_text}
        )
        results.append((domain, "created" if created else "updated"))

        # ✅ Links scrape karte waqt har request ke pehle bhi print lagao
        for a in soup.select("a[href]"):
            link = urljoin(domain, a["href"])
            if link.startswith(domain) and link not in visited:
                visited.add(link)
                try:
                    print(f"Scraping: {link}")   # ✅ yahan bhi
                    r = requests.get(link, headers=HEADERS, timeout=10, verify=False)
                    if r.status_code == 200:
                        sub_soup = BeautifulSoup(r.text, "html.parser")
                        sub_text = " ".join(sub_soup.stripped_strings)
                        obj, created = PageContent.objects.update_or_create(
                            url=link,
                            defaults={"content": sub_text}
                        )
                        results.append((link, "created" if created else "updated"))
                except:
                    results.append((link, "failed"))

    except Exception as e:
        results.append((domain, "failed"))

    return results
