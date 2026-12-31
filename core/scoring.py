from urllib.parse import urlparse

TARGET_BUSINESS_TYPE = {'gym','ecommerce','education','coaching','local_service','restaurant','cafe','dentist','salon'}

SOCIAL_DOMAINS = ("instagram.com", "facebook.com", "zomato.com", "swiggy.com",
                  "justdial.com", "tripadvisor.com", "tripadvisor.in", "magicpin.in")


def has_own_website(url):
    url = (url or "").strip().lower()
    if not url:
        return False
    if "://" not in url:
        url = "https://" + url
    host = urlparse(url).hostname or ""
    return not any(host == d or host.endswith("." + d) for d in SOCIAL_DOMAINS)


def has_own_website(url):
    url = (url or "").strip().lower()
    if not url:
        return False
    if "://" not in url:
        url = "https://" + url
    host = urlparse(url).hostname or ""
    return not any(host == d or host.endswith("." + d) for d in SOCIAL_DOMAINS)


def cal_score(lead):
    score = 0
    if (lead.get("business_type") or "").strip().lower() in TARGET_BUSINESS_TYPE:
        score += 30

    if has_own_website(lead.get("website")):
        score += 40
    elif (lead.get("website") or "").strip():   
        score += 10

    if (lead.get("contact") or "").strip():
        score += 20

    return score



# from database.db import pool

# with pool.connection() as conn:
#     for lead in conn.execute("SELECT * FROM leads").fetchall():
#         conn.execute(
#             "UPDATE leads SET rule_score = %s WHERE company_name = %s AND city = %s",
#             (cal_score(lead), lead["company_name"], lead["city"]),
#         )
# print("Scores updated")
