from database.db import pool
from langchain_text_splitters import RecursiveCharacterTextSplitter


text_splitter = RecursiveCharacterTextSplitter(
    chunk_size=800,
    chunk_overlap=120,
    separators=["\n\n", "\n", ". ", " ", ""],
)


def chunk_text(text):
    min_chars =20
    chunks = (c.strip() for c in text_splitter.split_text(text))
    return [chunk for chunk in chunks if len(chunk)>=min_chars]


def load_pages(lead_id= None):
    query = "select lead_id, url, content from scraped"
    params = ()

    if lead_id is not None:
        query+= " where lead_id= %s"
        params = (lead_id,)
    with pool.connection() as p:
        return p.execute(query+ " order by lead_id,id",params).fetchall()


def build_chunks(lead_id=None):
    chunks, seen = [], set()

    for page in load_pages(lead_id):
        for chunk in chunk_text(page['content']):
            key = (page['lead_id'],chunk.lower())
            if key in seen:
                continue
            seen.add(key)
            chunks.append({'lead_id':page['lead_id'],"url":page['url'],"content":chunk})
    
    return chunks


if __name__ == "__main__":
    chunks = build_chunks()
    print("Total chunks:", len(chunks))
    for c in chunks[:5]:
        print(f"\nLead {c['lead_id']} | {c['url']}\n{c['content'][:300]}")