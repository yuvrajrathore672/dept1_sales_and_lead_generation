from database.db import pool
from RAG.chunking import build_chunks
from RAG.embedding import embed_text

def pending_leads():
    with pool.connection() as p:
        rows = p.execute("select DISTINCT lead_id from scraped where lead_id not in (select lead_id from chunks) order by lead_id").fetchall()
        return [r['lead_id'] for r in rows]


def ingest_lead(lead_id):
    chunks = build_chunks(lead_id)
    vectors = embed_text([c["content"] for c in chunks])

    with pool.connection() as p ,p.transaction():
        p.execute("DELETE FROM  chunks where lead_id =%s",(lead_id,))
        for chunk , vector in zip(chunks,vectors):
            p.execute("INSERT INTO chunks(lead_id,url,content,embedding) VALUES(%s, %s, %s, %s::vector)",(lead_id,chunk['url'],chunk['content'],str(vector)))

        return len(chunks)

if __name__ == "__main__":
    for lead_id in pending_leads():
        print(f"Lead {lead_id}: {ingest_lead(lead_id)} chunks saved")

