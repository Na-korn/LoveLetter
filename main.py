import secrets
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field, ConfigDict
from database import init_db, get_connection

app = FastAPI()
init_db()

letters = {
    "001": {
        "title" : "รักนะ",
        "message" : "คิดถึง",
        "sender_name" : "Moo",
        "edit_token" : "test-delete"
    }
}

class LetterCreate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)
    
    title : str = Field(min_length=1, max_length=100)
    message : str = Field(min_length=1, max_length=1000)
    sender_name : str = Field(min_length=1, max_length=50)
    
@app.post("/letters", status_code=201)
def create_letter(letter: LetterCreate):
    slug = secrets.token_urlsafe(8)
    edit_token = secrets.token_urlsafe(16)
    letters[slug] = letter.model_dump()
    letters[slug]["edit_token"] = edit_token
    
    send = {"slug": slug, "edit_token" : edit_token, "link" : f"http://localhost:8000/l/{slug}"}
    return send

@app.get("/letters/{slug}")
def get_letter(slug: str):
    if slug not in letters:
        raise HTTPException(
            status_code=404,
            detail="ไม่พบจดหมาย"
        )
        
    letter = letters[slug]
    return {
        "title" : letter["title"],
        "message" : letter["message"],
        "sender_name" : letter["sender_name"]
    }

@app.delete("/letters/{slug}", status_code=204)
def delete_letter(slug:str, edit_token:str):
    if slug not in letters:
        raise HTTPException(
            status_code=404,
            detail="ไม่พบจดหมาย"
        )
    if edit_token != letters[slug].get("edit_token"):
        raise HTTPException(
            status_code=403,
            detail="ไม่มีสิทธิ์ลบ"
        )
    
    del letters[slug]