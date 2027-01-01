import sys
from datetime import date
from pathlib import Path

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


def lead_section(lead):
    findings, missing, gaps, opportunities = [], [], [], []
    for row in lead["research"]:
        key, _, text = row["summary"].partition(": ")
        link = f" ([source]({row['source']}))" if row["source"] != "-" else ""
        if key == "gap":
            gaps.append(f"- {text}")
        elif key == "opportunity":
            opportunities.append(f"- {text}{link}")
        elif text == "not found":
            missing.append(key)
        else:
            findings.append(f"- **{key.title()}:** {text}{link}")

    status = "Verified" if lead.get("verified_by_intern") else "Pending"
    lines = [
        f"## {lead['company_name']}",
        f"- Website: {lead.get('website') or 'not available'}",
        f"- Contact: {lead.get('contact') or 'not available'}",
        f"- Score: {lead.get('rule_score')}",
        f"- Intern verification: **{status}**",
        "\n### Findings", *(findings or ["- None"]),
        "\n### Not found (check by hand)", f"- {', '.join(missing) or 'None'}",
        "\n### Gaps", *(gaps or ["- No clear gap"]),
        "\n### Sales opportunities (draft)", *(opportunities or ["- None"]),
    ]
    return "\n".join(lines)


def build_report(business_type=None, city=None):
    leads = load(business_type, city)
    title = f"# Lead Research Report ({date.today()})\n\nCompanies: {len(leads)}"
    body = "\n\n---\n\n".join([title, *map(lead_section, leads)])

    folder = Path("reports")
    folder.mkdir(exist_ok=True)
    path = folder / f"{business_type or 'all'}_{city or 'all'}.md"
    path.write_text(body, encoding="utf-8")
    return path


if __name__ == "__main__":
    print("Report saved:", build_report(*sys.argv[1:3]))