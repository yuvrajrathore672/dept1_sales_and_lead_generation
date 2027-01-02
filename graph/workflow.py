from typing import TypedDict
import uuid



from langgraph.graph import END, START, StateGraph
from langgraph.checkpoint.postgres import PostgresSaver
from langgraph.types import Command, interrupt


from agents.research.researcher import research_lead
from core.scoring import has_own_website
from database.db import pool
from RAG.ingestion import ingest_lead, pending_leads
from scraping.new_collector import fetch_business, save_leads
from scraping.fetcher import scrape_site
from scraping.scrape_contact import save_contact
from scraping.scraping_pipe import save_scrape


LIMIT = 5


class State(TypedDict, total=False):
    business_type: str
    city: str
    collect: bool
    new_leads: int
    scraped: int
    researched: int
    errors: list[str]
    review_id: list[int]


def select(state, condition):
    with pool.connection() as p:
        return p.execute(
            f"SELECT * FROM leads WHERE business_type = %s AND city = %s AND {condition} "
            "ORDER BY rule_score DESC, id",
            (state["business_type"], state["city"]),).fetchall()

def run_each(state, step, ids, func):
    done, errors = 0, list(state.get("errors", []))
    for lead_id in ids:
        try:
            func(lead_id)
            done += 1
        except Exception as e:
            errors.append(f"{step}, lead {lead_id}: {e}")
    return done, errors


def collect(state):
    if not state.get("collect", True):
        return {"new_leads": 0}
    
    try:
        found = fetch_business(state["business_type"], state["city"])
        return {"new_leads": save_leads(found)}
    
    except Exception as e:
        return {"new_leads": 0, "errors": [f"collect: {e}"]}


def scrape(state):
    leads = [l for l in select(state, "status = 'new'") if has_own_website(l["website"])]
    leads = {l["id"]: l for l in leads[:5]}

    def one(lead_id):
        pages = scrape_site(leads[lead_id]["website"])
        saved = save_scrape(lead_id, pages)
        save_contact(lead_id, [c for pg in pages for c in pg["contacts"]])
        if not saved:
            raise RuntimeError("no pages scraped")

    done, errors = run_each(state, "scrape", leads, one)
    return {"scraped": done, "errors": errors}


def ingest(state):
    _,errors = run_each(state, "ingest", pending_leads(), ingest_lead)
    return {"errors": errors}


def research(state):
    todo = select(state, "id IN (SELECT lead_id FROM chunks) "
                         "AND id NOT IN (SELECT lead_id FROM research)")
    done, errors = run_each(state, "research", [l["id"] for l in todo], research_lead)
    return {"researched": done, "errors": errors}






builder = StateGraph(State)

builder.add_node("collect", collect)
builder.add_node("scrape", scrape)
builder.add_node("ingest", ingest)
builder.add_node("research", research)


builder.add_edge(START, "collect")
builder.add_edge("collect", "scrape")
builder.add_edge("scrape", "ingest")
builder.add_edge("ingest", "research")
builder.add_edge("research", END)



graph = builder.compile()


def run_pipeline(business_type, city, collect=True):
    return graph.invoke({
        "business_type": business_type.strip().lower(),
        "city": city.strip(),
        "collect": collect,
    })


if __name__ == "__main__":

    result = run_pipeline(
        business_type="restaurant",
        city="Mumbai",
        collect=True
    )

    print(result)