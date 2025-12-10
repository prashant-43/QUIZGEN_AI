import os
from dotenv import load_dotenv
from fastapi import FastAPI, UploadFile, File, HTTPException, Form, Depends, status
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, FileResponse, Response
from fastapi.security import OAuth2PasswordRequestForm
import PyPDF2
import google.generativeai as genai
import io
import json
import base64
from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas
from reportlab.lib.utils import simpleSplit
from bs4 import BeautifulSoup
from pydantic import BaseModel
from typing import List, Optional
from sqlalchemy.orm import Session

import models
import auth
from database import engine, SessionLocal

load_dotenv()

models.Base.metadata.create_all(bind=engine)

app = FastAPI()

# Enable CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Mount static files
app.mount("/static", StaticFiles(directory="static"), name="static")

# Temporary storage for generated PDFs
PDF_STORE = {}
import uuid

# Configure Gemini API
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
if GEMINI_API_KEY:
    genai.configure(api_key=GEMINI_API_KEY)

def extract_text_from_pdf(file_content: bytes) -> str:
    try:
        pdf_reader = PyPDF2.PdfReader(io.BytesIO(file_content))
        text = ""
        for i, page in enumerate(pdf_reader.pages):
            page_text = page.extract_text()
            if page_text:
                text += page_text + "\n"
            else:
                print(f"Warning: Could not extract text from page {i+1}")
        
        print(f"Extracted {len(text)} characters from PDF")
        return text
    except Exception as e:
        print(f"Error extracting text: {e}")
        return ""

class Question(BaseModel):
    question: str
    options: List[str] = []
    answer: str
    explanation: Optional[str] = None

class QuizData(BaseModel):
    questions: List[Question]

class UserCreate(BaseModel):
    username: str
    password: str

class ScoreCreate(BaseModel):
    score: int
    total_questions: int

@app.post("/register")
def register(user: UserCreate, db: Session = Depends(auth.get_db)):
    db_user = db.query(models.User).filter(models.User.username == user.username).first()
    if db_user:
        raise HTTPException(status_code=400, detail="Username already registered")
    hashed_password = auth.get_password_hash(user.password)
    new_user = models.User(username=user.username, hashed_password=hashed_password)
    db.add(new_user)
    db.commit()
    db.refresh(new_user)
    return {"username": new_user.username}

@app.post("/token")
async def login_for_access_token(form_data: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(auth.get_db)):
    user = db.query(models.User).filter(models.User.username == form_data.username).first()
    if not user or not auth.verify_password(form_data.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    access_token = auth.create_access_token(data={"sub": user.username})
    return {"access_token": access_token, "token_type": "bearer"}

@app.get("/users/me")
async def read_users_me(current_user: models.User = Depends(auth.get_current_user)):
    return {"username": current_user.username, "id": current_user.id}

@app.post("/submit-score")
async def submit_score(score_data: ScoreCreate, current_user: models.User = Depends(auth.get_current_user), db: Session = Depends(auth.get_db)):
    new_score = models.Score(
        score=score_data.score,
        total_questions=score_data.total_questions,
        user_id=current_user.id
    )
    db.add(new_score)
    db.commit()
    return {"message": "Score saved successfully"}

@app.get("/my-scores")
async def get_my_scores(current_user: models.User = Depends(auth.get_current_user), db: Session = Depends(auth.get_db)):
    scores = db.query(models.Score).filter(models.Score.user_id == current_user.id).order_by(models.Score.timestamp.desc()).all()
    return scores

@app.get("/my-quizzes")
async def get_my_quizzes(current_user: models.User = Depends(auth.get_current_user), db: Session = Depends(auth.get_db)):
    quizzes = db.query(models.Quiz).filter(models.Quiz.user_id == current_user.id).order_by(models.Quiz.created_at.desc()).all()
    # Don't send full questions list to list view to save bandwidth
    return [{"id": q.id, "title": q.title, "created_at": q.created_at, "question_count": len(json.loads(q.questions))} for q in quizzes]

@app.get("/quizzes/{quiz_id}")
async def get_quiz(quiz_id: int, current_user: models.User = Depends(auth.get_current_user), db: Session = Depends(auth.get_db)):
    quiz = db.query(models.Quiz).filter(models.Quiz.id == quiz_id, models.Quiz.user_id == current_user.id).first()
    if not quiz:
         raise HTTPException(status_code=404, detail="Quiz not found")
    
    return {"questions": json.loads(quiz.questions), "title": quiz.title}

@app.get("/")
async def read_root():
    return FileResponse('static/index.html', media_type='text/html')

@app.post("/generate-quiz")
async def generate_quiz(
    file: UploadFile = File(None), 
    text_input: str = Form(None),
    url_input: str = Form(None),
    mode: str = Form("rapid"), 
    difficulty: str = Form("medium"), 
    quiz_type: str = Form("quiz"),
    token: str = Form(None), # Optional token for saving
    db: Session = Depends(auth.get_db)
):
    if not GEMINI_API_KEY:
        raise HTTPException(status_code=500, detail="Gemini API Key not configured.")
    
    if not any([file, text_input, url_input]):
        raise HTTPException(status_code=400, detail="Please provide a PDF file, text, or URL.")

    try:
        text = ""
        quiz_title = "Generated Quiz"

        if file:
            if not file.filename.endswith('.pdf'):
                raise HTTPException(status_code=400, detail="Only PDF files are supported.")
            content = await file.read()
            text = extract_text_from_pdf(content)
            quiz_title = file.filename.replace(".pdf", "")
        
        elif url_input:
            try:
                response = requests.get(url_input)
                soup = BeautifulSoup(response.content, 'html.parser')
                # Remove script and style elements
                for script in soup(["script", "style"]):
                    script.decompose()
                text = soup.get_text()
                # Clean up text
                lines = (line.strip() for line in text.splitlines())
                chunks = (phrase.strip() for line in lines for phrase in line.split("  "))
                text = '\n'.join(chunk for chunk in chunks if chunk)
                
                if soup.title:
                    quiz_title = soup.title.string.strip()
                else:
                    quiz_title = "URL Quiz"
            except Exception as e:
                raise HTTPException(status_code=400, detail=f"Failed to fetch URL: {str(e)}")

        elif text_input:
            text = text_input
            quiz_title = "Text Quiz"
            if len(text) > 100:
                 quiz_title = f"Text: {text[:30]}..."

        if not text:
             raise HTTPException(status_code=400, detail="Could not extract text from source.")

        # Limit text to avoid token limits (simple truncation for MVP)
        truncated_text = text[:30000] 

        num_questions = 8
        if mode == "medium":
            num_questions = 15
        elif mode == "detailed":
            num_questions = 30

        if quiz_type == "flashcards":
            prompt = f"""
            Generate {num_questions} flashcards based on the following text.
            The difficulty level should be: {difficulty}.
            Return the result as a JSON object with a key "questions" which is a list of objects.
            Each object should have:
            - "question": The term or concept (Front of card)
            - "answer": The definition or explanation (Back of card)
            - "options": [] (Empty list, required for frontend compatibility)
            
            Text:
            {truncated_text}
            """
        elif quiz_type == "study_guide":
            prompt = f"""
            Generate a comprehensive study guide based on the following text.
            Include:
            1. Key Concepts & Definitions
            2. Important Dates or Formulas (if applicable)
            3. Summary of main points
            
            Format the output as Markdown.
            Return the result as a JSON object with a single key "study_guide" containing the markdown string.
            
            Text:
            {truncated_text}
            """
        else:
            prompt = f"""
            Generate a quiz with approximately {num_questions} questions based on the following text. 
            The difficulty level should be: {difficulty}.
            Return the result as a JSON object with a key "questions" which is a list of objects.
            Each object should have:
            - "question": The question string
            - "options": A list of 4 options
            - "answer": The correct option string (must match one of the options exactly)
            - "explanation": A brief explanation of why the answer is correct
            
            Text:
            {truncated_text}
            """

        model = genai.GenerativeModel('gemini-flash-latest')
        response = model.generate_content(prompt, generation_config={"response_mime_type": "application/json"})
        
        # Sanitize output for Windows consoles
        safe_response_text = response.text.encode('ascii', 'replace').decode('ascii')
        print(f"Raw Gemini Response: {safe_response_text}") # Debug logging

        response_text = response.text.strip()
        
        # Robust cleanup
        # Try to find JSON block
        import re
        json_match = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", response_text, re.DOTALL)
        if json_match:
            response_text = json_match.group(1)
        else:
            # Fallback: just find the first { and last }
            start = response_text.find("{")
            end = response_text.rfind("}")
            if start != -1 and end != -1:
                response_text = response_text[start:end+1]
        
        safe_parsed_text = response_text[:100].encode('ascii', 'replace').decode('ascii')
        if "study_guide" in response_text:
             # It's a study guide, return as is (but parsing JSON first)
             pass
        else:
             # Existing quiz logic check?
             pass
        
        print(f"Parsed JSON text: {safe_parsed_text}...")
        
        quiz_data = json.loads(response_text)
        
        # Save to DB if user is authenticated
        if token and token != "null":
            try:
                user = auth.get_user_from_token(token, db)
                if user:
                    # For study guides, we store differently or just reuse questions field with a special structure
                    # Reusing 'questions' column for simplicity, wrapping in specific structure if needed
                    # But wait, Study Guide is just text.
                    # Let's verify how frontend expects it.
                    pass
                    
                    content_to_save = json.dumps(quiz_data.get('questions', []))
                    if quiz_type == 'study_guide':
                         content_to_save = json.dumps({'study_guide': quiz_data.get('study_guide')})
                         
                    new_quiz = models.Quiz(
                        title=f"{'[Guide] ' if quiz_type == 'study_guide' else ''}{quiz_title}", 
                        questions=content_to_save,
                        user_id=user.id
                    )
                    db.add(new_quiz)
                    db.commit()
            except Exception as e:
                print(f"Warning: Could not save quiz: {e}")

        return quiz_data

    except HTTPException as he:
        raise he
    except Exception as e:
        print(f"Error generating quiz: {e}")
        raise HTTPException(status_code=500, detail=str(e))


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
