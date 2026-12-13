import secrets
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field, ConfigDict
from database import init_db, get_connection

app = FastAPI()
init_db()

class LetterCreate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)
    
    title : str = Field(min_length=1, max_length=100)
    message : str = Field(min_length=1, max_length=1000)
    sender_name : str = Field(min_length=1, max_length=50)
    
@app.post("/letters", status_code=201)
def create_letter(letter: LetterCreate):
    slug = secrets.token_urlsafe(8)
    edit_token = secrets.token_urlsafe(16)
    
    with get_connection() as conn:
        conn.execute("""
                     INSERT INTO letters (slug, edit_token, title, message, sender_name)
                     VALUES (?, ?, ?, ?, ?)
                     """,
                     (slug, edit_token, letter.title, letter.message, letter.sender_name)
                     )
    
    send = {"slug": slug, "edit_token" : edit_token, "link" : f"http://localhost:8000/l/{slug}"}
    return send

@app.get("/letters/{slug}")
def get_letter(slug: str):

    with get_connection() as conn:
        row = conn.execute(
            """
            SELECT title, message, sender_name
            FROM letters
            WHERE slug = ?
            """,
            (slug,)
        ).fetchone()
    if row is None:
        raise HTTPException(
            status_code=404,
            detail="ไม่พบจดหมาย"
        )
    return dict(row)


@app.delete("/letters/{slug}", status_code=204)
def delete_letter(slug:str, edit_token:str):
    with get_connection() as conn:
        row = conn.execute(
            """
            SELECT edit_token FROM letters
            WHERE slug = ?
            """,
            (slug,)
        ).fetchone()
        if row is None:
            raise HTTPException(
                status_code=404,
                detail="ไม่พบจดหมาย"
            )
        if row["edit_token"] != edit_token:
            raise HTTPException(
                status_code=403,
                detail="ไม่มีสิทธิ์ลบ"
            )
        conn.execute(
            """
            DELETE FROM letters
            WHERE slug = ?
            """,
            (slug,)
        ) 