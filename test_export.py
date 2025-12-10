import requests
import json

url = 'http://localhost:8000/export-pdf'
data = {
    "questions": [
        {
            "question": "What is the capital of France?",
            "options": ["London", "Berlin", "Paris", "Madrid"],
            "answer": "Paris"
        },
        {
            "question": "What is 2 + 2?",
            "options": ["3", "4", "5", "6"],
            "answer": "4"
        }
    ]
}

try:
    response = requests.post(url, json=data)
    print(f"Status Code: {response.status_code}")
    if response.status_code == 200:
        with open('test_quiz.pdf', 'wb') as f:
            f.write(response.content)
        print("PDF saved as test_quiz.pdf")
    else:
        print(f"Response: {response.text}")
except Exception as e:
    print(f"Error: {e}")
