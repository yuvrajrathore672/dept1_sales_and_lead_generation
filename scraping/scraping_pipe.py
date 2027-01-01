from core.scoring import cal_score, has_own_website
from database.db import pool
from scraping.fetcher import scrape_site
from scraping.scrape_contact import save_contact


limit = 10


def pick_leads():
    with pool.connection() as p:
        rows = p.execute("select * from leads where status='new' order by rule_score desc, id").fetchall()
    return [r for r in rows if has_own_website(r['website'])][:limit]


def save_scrape(lead_id,pages):
    pages = [p for p in pages if p['text']]
    with pool.connection() as p , p.transaction():
        if pages:
            p.execute("DELETE FROM scraped WHERE lead_id = %s", (lead_id,))
        for page in pages:
            p.execute("INSERT INTO scraped (lead_id, url, content) VALUES(%s,%s,%s)",(lead_id,page['url'],page['text']))
        p.execute("update leads set status = %s where id=%s",("scraped" if pages else "scrape_failed",lead_id))
    return len(pages)



if __name__ == "__main__":
    for lead in pick_leads():
        print("Scraping:", lead["company_name"], lead["website"])
        try:
            pages = scrape_site(lead['website'])
        except Exception as e:
            print("failed: ",e)
            pages = []
        print("saved pages",save_scrape(lead['id'],pages))
        save_contact(lead["id"], [c for p in pages for c in p["contacts"]])
