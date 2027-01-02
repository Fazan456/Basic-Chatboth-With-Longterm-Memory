from sentence_transformers import SentenceTransformer
from db import get_conn

embedder=SentenceTransformer("sentence-transformers/all-MiniLM-L6-v2")

def vec(x):
    return "["+",".join(str(float(v)) for v in x)+"]"

def embed(text):
    return vec(embedder.encode(text, normalize_embeddings=True))

def add_memory(user_id,memory_type,content,importance=0.5):
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute("""
                INSERT INTO memories(user_id,memory_type,content,importance,embedding)
                VALUES(%s,%s,%s,%s,%s::vector) RETURNING id
            """,(user_id,memory_type,content,float(importance),embed(content)))
            return cur.fetchone()[0]

def retrieve(user_id,query,top_k=5):
    q=embed(query)
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute("""
                SELECT id,memory_type,content,importance,created_at,
                       1-(embedding <=> %s::vector) AS semantic,
                       0.70*(1-(embedding <=> %s::vector))
                       +0.20*importance
                       +0.10*(1.0/(1.0+EXTRACT(EPOCH FROM (NOW()-created_at))/2592000.0))
                       AS score
                FROM memories
                WHERE user_id=%s AND active=TRUE
                ORDER BY score DESC LIMIT %s
            """,(q,q,user_id,top_k))
            rows=cur.fetchall()
    return [
        {"id":r[0],"memory_type":r[1],"content":r[2],"importance":float(r[3]),
         "created_at":r[4].isoformat(),"semantic_similarity":float(r[5]),"final_score":float(r[6])}
        for r in rows
    ]

def list_memories(user_id):
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute("""
                SELECT id,memory_type,content,importance,active,created_at,updated_at
                FROM memories WHERE user_id=%s ORDER BY id DESC
            """,(user_id,))
            rows=cur.fetchall()
    return [{"id":r[0],"memory_type":r[1],"content":r[2],"importance":float(r[3]),
             "active":r[4],"created_at":r[5].isoformat(),"updated_at":r[6].isoformat()} for r in rows]

def deactivate(user_id,memory_id):
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute("UPDATE memories SET active=FALSE,updated_at=NOW() WHERE user_id=%s AND id=%s",
                        (user_id,memory_id))

def delete_one(user_id,memory_id):
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute("DELETE FROM memories WHERE user_id=%s AND id=%s",(user_id,memory_id))

def delete_all(user_id):
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute("DELETE FROM memories WHERE user_id=%s",(user_id,))

def add_message(user_id,role,content):
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute("INSERT INTO messages(user_id,role,content) VALUES(%s,%s,%s)",
                        (user_id,role,content))

def recent_messages(user_id,limit=8):
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute("""
                SELECT role,content FROM messages
                WHERE user_id=%s ORDER BY id DESC LIMIT %s
            """,(user_id,limit))
            rows=cur.fetchall()
    rows.reverse()
    return [{"role":r[0],"content":r[1]} for r in rows]

def old_messages(user_id,limit=30):
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute("""
                SELECT role,content FROM messages
                WHERE user_id=%s ORDER BY id DESC LIMIT %s
            """,(user_id,limit))
            rows=cur.fetchall()
    rows.reverse()
    return [{"role":r[0],"content":r[1]} for r in rows]

def get_summary(user_id):
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT summary FROM conversation_summaries WHERE user_id=%s",(user_id,))
            row=cur.fetchone()
    return row[0] if row else ""

def save_summary(user_id,summary):
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute("""
                INSERT INTO conversation_summaries(user_id,summary)
                VALUES(%s,%s)
                ON CONFLICT(user_id)
                DO UPDATE SET summary=EXCLUDED.summary,updated_at=NOW()
            """,(user_id,summary))
