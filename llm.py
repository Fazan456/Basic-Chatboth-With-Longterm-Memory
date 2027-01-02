import os, json, re
from groq import Groq
from dotenv import load_dotenv

load_dotenv()
client=Groq(api_key=os.environ["GROQ_API_KEY"])
MODEL=os.getenv("GROQ_MODEL","llama-3.1-8b-instant")

def complete(messages,temperature=0.2):
    r=client.chat.completions.create(model=MODEL,messages=messages,temperature=temperature)
    return r.choices[0].message.content

def extract_memories(text):
    system="""
Extract only useful long-term memories from the user's message.
Return ONLY JSON:
{"memories":[{"type":"semantic","content":"standalone memory","importance":0.8}]}
Allowed types: semantic, episodic, procedural.
Do not store greetings, thanks, or temporary requests.
If nothing is useful return {"memories":[]}.
"""
    raw=complete([{"role":"system","content":system},{"role":"user","content":text}],0)
    try:
        return json.loads(raw).get("memories",[])
    except Exception:
        m=re.search(r"\{[\s\S]*\}",raw)
        if not m: return []
        try: return json.loads(m.group(0)).get("memories",[])
        except Exception: return []

def find_conflict(new_memory,candidates):
    if not candidates: return None
    items="\n".join(f"{m['id']}: {m['content']}" for m in candidates)
    prompt=f"""Existing memories:
{items}

New memory:
{new_memory}

If the new memory clearly contradicts or replaces ONE existing memory,
return only that numeric ID. Otherwise return NONE."""
    ans=complete([{"role":"user","content":prompt}],0).strip()
    if ans.upper()=="NONE": return None
    m=re.search(r"\d+",ans)
    return int(m.group()) if m else None

def summarize(messages,previous=""):
    if not messages: return previous
    transcript="\n".join(f"{m['role']}: {m['content']}" for m in messages)
    prompt=f"""Create a compact conversation summary for future context.
Previous summary:
{previous or 'None'}

Conversation:
{transcript}

Keep important goals, decisions, preferences, and ongoing project context.
Remove greetings, repetition, and temporary details.
Return only the summary."""
    return complete([{"role":"user","content":prompt}],0)
