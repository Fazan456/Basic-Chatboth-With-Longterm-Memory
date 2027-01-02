import os
from pathlib import Path
from fastapi import FastAPI, Request, HTTPException
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates

from db import init_db
from schemas import ChatRequest
from memory import (
    add_memory,retrieve,list_memories,deactivate,delete_one,delete_all,
    add_message,recent_messages,old_messages,get_summary,save_summary
)
from llm import complete,extract_memories,find_conflict,summarize

app=FastAPI(title="Personalized Agent with Long-Term Memory")
BASE=Path(__file__).resolve().parent
templates=Jinja2Templates(directory=str(BASE/"templates"))
MAX_RECENT=int(os.getenv("MAX_RECENT_MESSAGES","8"))
TOP_K=int(os.getenv("MEMORY_TOP_K","5"))

@app.on_event("startup")
def startup():
    init_db()

@app.get("/",response_class=HTMLResponse)
def home(request:Request):
    return templates.TemplateResponse(request=request,name="index.html",context={})

@app.post("/chat")
def chat_endpoint(payload:ChatRequest):
    user_id=payload.user_id.strip()
    user_message=payload.message.strip()
    if not user_id or not user_message:
        raise HTTPException(400,"user_id and message are required")

    relevant=retrieve(user_id,user_message,TOP_K)
    recent=recent_messages(user_id,MAX_RECENT)
    summary=get_summary(user_id)

    memory_text="\n".join("- "+m["content"] for m in relevant) or "No relevant memory."
    system=f"""You are a personalized AI assistant.
Use memory only when it is relevant.
Long-term memories:
{memory_text}

Older conversation summary:
{summary or 'None'}"""

    messages=[{"role":"system","content":system}]+recent+[{"role":"user","content":user_message}]
    answer=complete(messages,0.2)

    add_message(user_id,"user",user_message)
    add_message(user_id,"assistant",answer)

    created=[]
    for item in extract_memories(user_message):
        content=str(item.get("content","")).strip()
        if not content: continue
        memory_type=str(item.get("type","semantic")).lower()
        if memory_type not in {"semantic","episodic","procedural"}:
            memory_type="semantic"
        importance=max(0.0,min(1.0,float(item.get("importance",0.5))))

        candidates=retrieve(user_id,content,5)
        conflict_id=find_conflict(content,candidates)
        if conflict_id is not None:
            deactivate(user_id,conflict_id)

        memory_id=add_memory(user_id,memory_type,content,importance)
        created.append({"id":memory_id,"content":content,"replaced_memory_id":conflict_id})

    history=old_messages(user_id,30)
    if len(history)>=12:
        older=history[:-MAX_RECENT]
        if older:
            save_summary(user_id,summarize(older,summary))

    return {"answer":answer,"retrieved_memories":relevant,"created_memories":created}

@app.get("/memories/{user_id}")
def memories(user_id:str):
    return {"memories":list_memories(user_id)}

@app.delete("/memories/{user_id}/{memory_id}")
def remove_one(user_id:str,memory_id:int):
    delete_one(user_id,memory_id)
    return {"status":"deleted"}

@app.delete("/memories/{user_id}")
def remove_all(user_id:str):
    delete_all(user_id)
    return {"status":"all memories deleted"}



if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8080, reload=True)