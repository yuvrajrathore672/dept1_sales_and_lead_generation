import requests
from bs4 import BeautifulSoup

from urllib.parse import urldefrag, urljoin , urlparse
import time
import sys 

from playwright.sync_api import sync_playwright, Error as PlaywrightError
from scraping.scrape_contact import find_contacts


KEYWORDS = ("about", "service", "contact", "price", "pricing", "membership", "program", "book","testimonial", "review", "dining", "menu", "reservation", "offer", "package", "order")


def render(url):
    with sync_playwright() as s:
        browser = s.chromium.launch()
        try:
            page = browser.new_page()
            page.goto(url, wait_until="load",timeout=30000)
            page.wait_for_timeout(3000)
            return page.content(), page.url
        finally:
            browser.close()

        

def get_soup(url):
    res = requests.get(url,headers={"User-Agent": "dept1-lead-collector/0.1"},timeout=20)
    if "text/html" not in res.headers.get('Content-Type',""):
        raise ValueError("not an HTML page")

    soup = BeautifulSoup(res.text,"html.parser")
    if len(soup.get_text(" ",strip=True))>=200:
        return soup, res.url

    html, final_url = render(url)
    return BeautifulSoup(html, "html.parser"), final_url


def find_internal_links(soup,final_url):
    site = urlparse(final_url).netloc
    links = []

    for a in soup.find_all("a",href=True):
        url = urldefrag(urljoin(final_url,a["href"])).url
        same_site = urlparse(url).netloc == site
        useful= any(word in url.lower() for word in KEYWORDS)

        if same_site and useful and url!=final_url and url not in links:
            links.append(url)

    return links


def clean_text(soup):
    for tag in soup(['script','style','noscript']):
        tag.decompose()

    return "\n".join(soup.stripped_strings)


def scrape_site(url,max_page=8):
    if not url.startswith(("http://", "https://")):
        url  = "https://" + url

    try:
        soup , homepage_url = get_soup(url)
    except (requests.RequestException, ValueError, PlaywrightError) as e:
        print('not able to open', url, "-",e)
        return []

    links = find_internal_links(soup,homepage_url)
    text = clean_text(soup)                                  
    pages = [{"url": homepage_url,"text": text,"contacts": find_contacts(text, soup)}]

    for link in links[:max_page-1]:
        time.sleep(2)
        try:
            page,final_url = get_soup(link)
        except (requests.RequestException, ValueError, PlaywrightError) as e:
            print("skipped", link, "-", e)
            continue
        text = clean_text(page)                              
        pages.append({"url": final_url, "text": text,"contacts": find_contacts(text, page)})

    return pages



if __name__ == "__main__":
    for page in scrape_site(sys.argv[1]):
        print(f"\n{page['url']}  ({len(page['text'])} characters)")
        print(page["text"][:200])



