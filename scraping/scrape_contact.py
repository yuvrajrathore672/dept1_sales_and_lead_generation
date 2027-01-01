import re
from urllib.parse import unquote

from core.scoring import cal_score
from database.db import pool

PATTERN = re.compile(
    r"[\w.+-]+@[\w-]+\.[\w.-]*[a-zA-Z]"                      
    r"|(?<!\d)(?:\+91[\s-]?|0)?[6-9]\d{4}[\s-]?\d{5}(?!\d)" 
    r"|(?<!\d)0\d{2,4}[\s-]?\d{6,8}(?!\d)")


def find_contacts(text, soup=None):
    if soup:
        links = [unquote(a["href"]).split("?")[0] for a in soup.find_all("a", href=True) if a["href"].startswith(("tel:", "mailto:", "https://wa.me/"))]
        text = " ".join(links) + " " + text

    return list(dict.fromkeys(PATTERN.findall(text)))


def save_contact(lead_id, contacts):
    if not contacts:
        return
    value = ", ".join(list(dict.fromkeys(contacts))[:3])
    with pool.connection() as p:
        lead = p.execute(
            "UPDATE leads SET contact = %s WHERE id = %s AND COALESCE(contact, '') = '' RETURNING *",
            (value, lead_id),
        ).fetchone()
        if lead:
            p.execute("UPDATE leads SET rule_score = %s WHERE id = %s",
                         (cal_score(lead), lead_id))


if __name__ == "__main__":   
    with pool.connection() as p:
        rows = p.execute("SELECT lead_id, content FROM scraped").fetchall()
    for row in rows:
        save_contact(row["lead_id"], find_contacts(row["content"]))
    print("Done")