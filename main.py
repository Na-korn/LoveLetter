import secrets
import json
from fastapi import FastAPI, HTTPException, Header
from pydantic import BaseModel, Field, ConfigDict
from database import init_db, get_connection
import sqlite3

app = FastAPI()
init_db()

class LetterCreate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)
    
    title : str = Field(min_length=1, max_length=100)
    message : str = Field(min_length=1, max_length=1000)
    sender_name : str = Field(min_length=1, max_length=50)
    
class MemoryCreate(BaseModel):
    text : str = Field(min_length=1, max_length=800)
    
class QuestionCreate(BaseModel):
    question : str = Field(min_length=1, max_length=500)
    choices : list[str] = Field(min_length=2, max_length=4)
    answer : int = Field(ge=0)
    
class AnswerSubmit(BaseModel):
    choice: int = Field(ge=0)
    
def get_owned_letter(conn, slug:str, edit_token:str):
    row = conn.execute(
        """
        SELECT id, edit_token FROM letters 
        WHERE slug = ?
        """,
        (slug,)
    ).fetchone()
    
    if row is None:
        raise HTTPException(status_code=404, detail="ไม่พบจดหมาย")
    if row["edit_token"] != edit_token:
        raise HTTPException(status_code=403, detail="ไม่มีสิทธิ์")
    return row["id"]

def get_letter_id(conn, slug:str):
    
    row = conn.execute(
        """
        SELECT id FROM letters
        WHERE slug = ?
        """,
        (slug,)
    ).fetchone()
    
    if row is None:
        raise HTTPException(status_code=404, detail="ไม่พบจดหมาย")
    return row["id"]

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
def delete_letter(slug:str, edit_token:str = Header()):
    with get_connection() as conn:
        get_owned_letter(conn, slug, edit_token)
        conn.execute(
            """
            DELETE FROM letters
            WHERE slug = ?
            """,
            (slug,)
        ) 
        
@app.post("/letters/{slug}/memories", status_code=201)
def memory_create(slug:str, memory:MemoryCreate, edit_token:str = Header()):
    with get_connection() as conn:
    
        letter_id = get_owned_letter(conn, slug, edit_token)
        
        cursor = conn.execute(
            """
            INSERT INTO memories (letter_id, text)
            VALUES (?, ?)
            """,
            (letter_id, memory.text)
        )

        return {"id":cursor.lastrowid, "text":memory.text}
    
@app.get("/letters/{slug}/memories", status_code=200)
def memory_get(slug:str, edit_token:str = Header()):
    with get_connection() as conn:
        
        letter_id = get_owned_letter(conn, slug, edit_token)
        
        rows = conn.execute(
            """
            SELECT id, text FROM memories
            WHERE letter_id = ?
            """,
            (letter_id,)
        ).fetchall()
        
        return [dict(r) for r in rows]
    
@app.delete("/letters/{slug}/memories/{memory_id}", status_code=204)
def memory_delete(slug:str, memory_id:int, edit_token:str = Header()):
    with get_connection() as conn:
        
        letter_id = get_owned_letter(conn, slug, edit_token)
        
        cursor = conn.execute(
            """
            DELETE FROM memories
            WHERE id = ? AND letter_id = ?
            """,
            (memory_id, letter_id)
        )
        
        if cursor.rowcount == 0:
            raise HTTPException(status_code=404, detail="ไม่พบความทรงจำ")
        
@app.post("/letters/{slug}/questions", status_code=201)
def questions_create(slug:str, question:QuestionCreate, edit_token:str=Header()):
    if question.answer >= len(question.choices):
        raise HTTPException(status_code=422, detail="answer ต้องตรงกับตัวเลือกที่มีอยู่")
    with get_connection() as conn:
        
        letter_id = get_owned_letter(conn, slug, edit_token)
        
        choice_json = json.dumps(question.choices, ensure_ascii=False)
        
        cursor = conn.execute(
            """
            INSERT INTO quiz_questions (letter_id, question, choices, answer)
            VALUES (?, ?, ?, ?)
            """,
            (letter_id, question.question, choice_json, question.answer)
        )
        
        return {"id":cursor.lastrowid, "question":question.question}
    
@app.get("/letters/{slug}/questions", status_code=200)
def questions_get(slug:str, edit_token:str = Header()):
    with get_connection() as conn:
        
        letter_id = get_owned_letter(conn, slug, edit_token)
        
        rows = conn.execute(
            """
            SELECT id, question, choices, answer
            FROM quiz_questions
            WHERE letter_id = ?
            """,
            (letter_id,)
        ).fetchall()
        
        result = []
        for r in rows:
            item = dict(r)
            item["choices"] = json.loads(item["choices"])
            result.append(item)
            
        return result
    
@app.delete("/letters/{slug}/questions/{question_id}", status_code=204)
def questions_delete(slug:str, question_id:int, edit_token:str = Header()):
    with get_connection() as conn:
        
        letter_id = get_owned_letter(conn, slug, edit_token)
        
        cursor = conn.execute(
            """
            DELETE FROM quiz_questions
            WHERE id = ? AND letter_id = ?
            """,
            (question_id, letter_id)
        )
        
        if cursor.rowcount == 0:
                    raise HTTPException(status_code=404, detail="ไม่พบคำถาม")
                
@app.get("/letters/{slug}/quiz", status_code=200)
def quiz_get(slug:str):
    with get_connection() as conn:
        
        letter_id = get_letter_id(conn, slug)
        
        rows = conn.execute(
            """
            SELECT id, question, choices
            FROM quiz_questions
            WHERE letter_id = ?  
            """,
            (letter_id,)
        ).fetchall()
        
        result = []
        for r in rows:
            item = dict(r)
            item["choices"] = json.loads(item["choices"])
            result.append(item)
            
        return result
    
@app.post("/letters/{slug}/quiz/{question_id}/answer", status_code=201)
def submit_answer(slug:str, question_id:int, submit:AnswerSubmit):
    
    with get_connection() as conn:
        
        letter_id = get_letter_id(conn, slug)
        
        row = conn.execute(
            """
            SELECT choices, answer FROM quiz_questions
            WHERE id = ? AND letter_id = ?
            """,
            (question_id, letter_id)
        ).fetchone()
        
        if row is None:
            raise HTTPException(status_code=404, detail="ไม่พบคำถาม")
        
        choices = json.loads(row["choices"])
        if submit.choice >= len(choices):
            raise HTTPException(status_code=422, detail="ตอบเฉพาะตัวเลือกที่มี")
        
        is_correct = 1 if submit.choice == row["answer"] else 0
        
        try:
            conn.execute(
                """
                INSERT INTO quiz_answers (question_id, choice, is_correct)
                VALUES (?, ?, ?)
                """,
                (question_id, submit.choice, is_correct)
            )
        except sqlite3.IntegrityError:
            raise HTTPException(status_code=409, detail="ตอบข้อนี้ไปแล้ว")
        
    return {"correct": bool(is_correct)}

@app.delete("/letters/{slug}/quiz/answers", status_code=204)
def reset_quiz(slug:str, edit_token:str = Header()):
    
    with get_connection() as conn:
        
        letter_id = get_owned_letter(conn, slug, edit_token)
        
        cursor = conn.execute(
            """
            DELETE FROM quiz_answers
            WHERE question_id 
            IN (SELECT id FROM quiz_questions WHERE letter_id = ?)
            """,
            (letter_id,)
        )