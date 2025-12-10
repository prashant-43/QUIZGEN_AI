import google.generativeai as genai
import os
from dotenv import load_dotenv
import json

load_dotenv()

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
if not GEMINI_API_KEY:
    print("Error: GEMINI_API_KEY not found.")
    exit(1)

genai.configure(api_key=GEMINI_API_KEY)

def reproduce_issue():
    text = "Python is a high-level, general-purpose programming language. Its design philosophy emphasizes code readability with the use of significant indentation."
    
    prompt = f"""
    Generate a quiz with approximately 2 questions based on the following text. 
    The difficulty level should be: medium.
    Return the result as a JSON object with a key "questions" which is a list of objects.
    Each object should have:
    - "question": The question string
    - "options": A list of 4 options
    - "answer": The correct option string (must match one of the options exactly)
    
    Text:
    {text}
    """

    model = genai.GenerativeModel('gemini-flash-latest')
    try:
        response = model.generate_content(prompt, generation_config={"response_mime_type": "application/json"})
        print("Raw Response Text:")
        print(response.text)
        
        # Simulate current backend logic
        print("\nAttempting to parse with json.loads()...")
        quiz_data = json.loads(response.text)
        print("Success! Parsed JSON.")
        print(quiz_data)
        
    except Exception as e:
        print(f"\nCaught Exception: {e}")

if __name__ == "__main__":
    reproduce_issue()
