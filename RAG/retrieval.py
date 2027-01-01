from database.db import pool
from RAG.embedding import embed_text

import sys

def retrieve(lead_id,query,k=4):
    vector = str(embed_text([query])[0])
    
    with pool.connection() as p:
        return p.execute("select url,content,1-(embedding <=> %s::vector) as score from chunks where lead_id = %s order by embedding <=> %s::vector limit %s",(vector, lead_id, vector, k)).fetchall()

if __name__ == "__main__":
    lead_id, question = int(sys.argv[1]), sys.argv[2]
    for row in retrieve(lead_id, question):
        print(f"\n[{row['score']:.3f}] {row['url']}\n{row['content'][:300]}")


