import requests
import sys
from database.db import pool
from core.scoring import cal_score

OVERPASS_URL =  "https://overpass-api.de/api/interpreter"

TYPES = {
    "gym": '["leisure"="fitness_centre"]',
    "restaurant": '["amenity"="restaurant"]',
    "cafe": '["amenity"="cafe"]',
    "dentist": '["amenity"="dentist"]',
    "salon": '["shop"~"^(hairdresser|beauty)$"]',
}


def fetch_business(business_type,city):
    city = city.strip()

    query = f"""[out:json][timeout:60];
            area["name"="{city}"]["boundary"="administrative"]->.city;
            nwr{TYPES[business_type]}(area.city);
            out tags;"""

    res = requests.post(OVERPASS_URL,data={'data':query},
                        timeout=90,headers={"User-Agent": "dept1-lead-collector/0.1"})

    leads = []
    for item in res.json()['elements']:
        tags = item.get("tags",{})
        if not tags.get('name'):
            continue
        leads.append({
            "company_name":tags['name'].strip(),
            "website": tags.get("website") or tags.get("contact:website"),
            "business_type": business_type,
            "city": city,
            "contact": tags.get("phone") or tags.get("contact:phone")
                       or tags.get("email") or tags.get("contact:email"),
        })

    return leads



def save_leads(leads):
    added = 0
    with pool.connection() as p:
        for lead in leads:
            exists =  p.execute("select 1 from leads where company_name = %s and city=%s",(lead['company_name'],lead['city'])).fetchone()
            if exists:
                continue

            p.execute("INSERT INTO leads(company_name,website,business_type, city,contact, rule_score) VALUES(%s, %s, %s, %s, %s, %s)",(lead['company_name'],lead['website'],lead['business_type'],lead['city'],lead['contact'],cal_score(lead)))

            added+=1
    return added


if __name__ == "__main__":
    business_type, city = sys.argv[1], sys.argv[2]
    found = fetch_business(business_type, city)
    print(f"Found {len(found)} businesses")
    print(f"Added {save_leads(found)} new leads")