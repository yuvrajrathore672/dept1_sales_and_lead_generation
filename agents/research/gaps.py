from langchain_core.output_parsers import PydanticOutputParser
from langchain_core.prompts import ChatPromptTemplate
from pydantic import BaseModel

from core.llm import client
from database.db import pool

SERVICES = ["Website and landing pages", "SEO", "Social media management",
            "Performance ads", "Content and design", "Email and WhatsApp marketing"]


GAP_RULES = {
    "enquiry": "Website and landing pages",
    "ordering": "Website and landing pages",
    "membership": "Website and landing pages",
    "reviews": "Content and design",
    "promotion": "Performance ads",
}


class Opportunity(BaseModel):
    service: str
    based_on: str
    pitch: str

class Opportunities(BaseModel):
    items: list[Opportunity]


parser = PydanticOutputParser(pydantic_object=Opportunities)

prompt = ChatPromptTemplate.from_messages([
    ("system", """You help a marketing agency find sales opportunities.
    Suggest at most 3, using ONLY the findings given.
    - service must be exactly one of: {services}
    - based_on must be the key of the finding that supports it
    - pitch: under 30 words, no promised results, do not claim anything is missing
    - Skip a suggestion if the business already does that well. Fewer is better.
    {format_instructions}"""),
    ("human", "Business type: {business_type}\n\nFindings:\n{findings}"),
])



def find_suggestions(lead_id):
    with pool.connection() as p:
        lead = p.execute("SELECT * FROM leads WHERE id = %s", (lead_id,)).fetchone()
        rows = p.execute("SELECT summary, source FROM research WHERE lead_id = %s",(lead_id,)).fetchall()

    found , results = {} , []
    for row in rows:
        key, _  , answer = row['summary'].partition(": ")
        if key in ("gap","opportunity"):
            continue
        if answer != "not found":
            found[key] = (answer, row["source"])
        elif key in GAP_RULES:
            results.append((f"gap: {key} not found on scraped pages, suggest "
                            f"{GAP_RULES[key]} (verify)", "-"))


    if found:
        chain = prompt | client() | parser
        reply = chain.invoke({
            "services": ", ".join(SERVICES),
            "business_type": lead["business_type"],
            "findings": "\n".join(f"{k}: {a}" for k, (a, _) in found.items()),
            "format_instructions": parser.get_format_instructions(),
        })

        for item in reply.items[:3]:
            if item.service in SERVICES and item.based_on in found:
                results.append((f"opportunity: {item.service}: {item.pitch}",
                                found[item.based_on][1]))

    with pool.connection() as p, p.transaction():
        p.execute("""DELETE FROM research WHERE lead_id = %s AND (summary LIKE 'gap:%%' OR summary LIKE 'opportunity:%%')""", (lead_id,))
        for summary, source in results:
            p.execute("INSERT INTO research (lead_id, summary, source) VALUES (%s, %s, %s)",(lead_id, summary, source))

    for summary, source in results:
        print(summary, f"({source})")
    if not results:
        print("No clear gap or opportunity")                            
