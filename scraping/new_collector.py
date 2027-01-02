import sys
import time
from urllib.parse import quote_plus

from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait

from core.scoring import cal_score
from database.db import pool


def clean_value(value, prefix=""):
    if not value:
        return None
    value = value.strip()
    if prefix and value.startswith(prefix):
        value = value[len(prefix):].strip()
    return None if not value or value.lower() == "not found" else value


def get_attr(driver, selector, attr, prefix=""):
    found = driver.find_elements(By.CSS_SELECTOR, selector)
    if not found:
        return None
    return clean_value(found[0].get_attribute(attr), prefix)


def collect_links(driver, wait, query, max_scrolls=8):
    driver.get(f"https://www.google.com/maps/search/{quote_plus(query)}?hl=en")
    feed = wait.until(EC.presence_of_element_located((By.CSS_SELECTOR, 'div[role="feed"]')))

    previous, stuck = 0, 0
    while stuck < max_scrolls:  
        count = len(driver.find_elements(By.CSS_SELECTOR, "a.hfpxzc"))
        stuck = stuck + 1 if count == previous else 0
        previous = count
        print(f"\rLoaded {count} results...", end="")
        driver.execute_script("arguments[0].scrollTop = arguments[0].scrollHeight", feed)
        time.sleep(2)
    print()

    return [
        (a.get_attribute("aria-label"), a.get_attribute("href"))
        for a in driver.find_elements(By.CSS_SELECTOR, "a.hfpxzc")
    ]


def fetch_business(business_type, city, query=None, max_scrolls=8, max_results=None):
    business_type = business_type.strip().lower()
    city = city.strip()
    search_query = (query or f"{business_type} in {city}").strip()

    options = webdriver.ChromeOptions()
    options.add_argument("--lang=en-US")
    options.add_argument("--start-maximized")

    driver = webdriver.Chrome(options=options)
    wait = WebDriverWait(driver, 20)
    leads = []
    seen = set()

    try:
        print("\nSearching:", search_query)
        places = collect_links(driver, wait, search_query, max_scrolls=max_scrolls)

        for i, (name, url) in enumerate(places, 1):
            if max_results and len(leads) >= max_results:
                break
            name = clean_value(name)
            if not name or not url:
                continue

            source_url = url.split("?")[0]
            if source_url in seen:
                continue
            seen.add(source_url)

            try:
                driver.get(url)
                wait.until(EC.presence_of_element_located((
                    By.CSS_SELECTOR,
                    '[data-item-id="address"], [data-item-id^="phone:tel:"], [data-item-id="authority"]',
                )))
                time.sleep(2)

                leads.append({
                    "company_name": name,
                    "website": get_attr(driver, 'a[data-item-id="authority"]', "href"),
                    "business_type": business_type,
                    "city": city,
                    "contact": get_attr(driver, '[data-item-id^="phone:tel:"]', "data-item-id", "phone:tel:"),
                    "address": get_attr(driver, '[data-item-id="address"]', "aria-label", "Address:"),
                    "source": "google_maps",
                    "source_url": source_url,
                })
                print(f"{i}/{len(places)}: {name}")
            except Exception as e:
                print(f"Skipped {i} ({name}): {type(e).__name__}")
    finally:
        driver.quit()

    return leads


def find_existing_lead(conn, lead):

    company_name = lead["company_name"]
    city = lead.get("city") or ""
    website = lead.get("website")

    if website:
        row = conn.execute("""SELECT * FROM leads WHERE LOWER(website) = LOWER(%s) LIMIT 1""",(website,)).fetchone()
        if row:
            return row

    return conn.execute("""SELECT * FROM leads WHERE LOWER(company_name) = LOWER(%s) AND LOWER(COALESCE(city, '')) = LOWER(%s) ORDER BY id LIMIT 1""",(company_name, city)).fetchone()


def save_leads(leads):
    added = 0
    updated = 0

    with pool.connection() as p:
        for lead in leads:
            company_name = clean_value(lead.get("company_name"))

            if not company_name:
                continue

            row_data = {
                "company_name": company_name,
                "website": clean_value(lead.get("website")),
                "business_type": clean_value(lead.get("business_type")),
                "city": clean_value(lead.get("city")),
                "contact": clean_value(lead.get("contact")),
            }

            existing = find_existing_lead(p, row_data)

            if existing:
                merged = p.execute(
                    """
                    UPDATE leads
                    SET
                        website = COALESCE(NULLIF(website, ''), %s),
                        business_type = COALESCE(NULLIF(business_type, ''), %s),
                        city = COALESCE(NULLIF(city, ''), %s),
                        contact = COALESCE(NULLIF(contact, ''), %s)
                    WHERE id = %s
                    RETURNING *
                    """,
                    (
                        row_data["website"],
                        row_data["business_type"],
                        row_data["city"],
                        row_data["contact"],
                        existing["id"]
                    )
                ).fetchone()

                new_score = cal_score(merged)

                if merged["rule_score"] != new_score:
                    p.execute(
                        """
                        UPDATE leads
                        SET rule_score = %s
                        WHERE id = %s
                        """,
                        (new_score, existing["id"])
                    )

                if any(
                    merged[col] != existing[col]
                    for col in (
                        "website",
                        "business_type",
                        "city",
                        "contact"
                    )
                ) or new_score != existing["rule_score"]:

                    updated += 1

                continue

            # Insert new business
            p.execute(
                """
                INSERT INTO leads
                (
                    company_name,
                    contact,
                    website,
                    city,
                    business_type,
                    rule_score
                )
                VALUES (%s, %s, %s, %s, %s, %s)
                """,
                (
                    row_data["company_name"],
                    row_data["contact"],
                    row_data["website"],
                    row_data["city"],
                    row_data["business_type"],
                    cal_score(row_data)
                )
            )

            added += 1

    print(f"DB sync: added {added}, updated {updated}")

    return added
