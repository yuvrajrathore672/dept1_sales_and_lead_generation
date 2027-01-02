import sys

from database.db import pool



def load(business_type=None, city=None):
    query = "SELECT * FROM leads WHERE id IN (SELECT lead_id FROM research)"
    params = []
    if business_type:
        query += " AND business_type = %s"
        params.append(business_type)
    if city:
        query += " AND city ILIKE %s"
        params.append(city)

    with pool.connection() as p:
        leads = p.execute(query + " ORDER BY rule_score DESC, id", params).fetchall()
        for lead in leads:
            lead["research"] = p.execute(
                "SELECT summary, source FROM research WHERE lead_id = %s ORDER BY id",
                (lead["id"],),
            ).fetchall()
    return leads


def format_lead(lead):
    result = {
        "id": lead["id"],
        "company_name": lead["company_name"],
        "website": lead["website"],
        "contact": lead["contact"],
        "score": lead["rule_score"],
        "review_status": lead["review_status"],
        "findings": [],
        "missing": [],
        "gaps": [],
        "opportunities": [],
    }

    for row in lead["research"]:
        key, _, text = row["summary"].partition(": ")
        source = None if row["source"] == "-" else row["source"]

        if key == "gap":
            result["gaps"].append(text)
        elif key == "opportunity":
            result["opportunities"].append({"text": text, "source": source})
        elif text == "not found":
            result["missing"].append(key)
        else:
            result["findings"].append({"key": key, "text": text, "source": source})

    return result


def get_results(business_type=None, city=None):
    return [format_lead(lead) for lead in load(business_type, city)]


if __name__ == "__main__":
    for lead in get_results(*sys.argv[1:3]):
        print(lead, "\n")