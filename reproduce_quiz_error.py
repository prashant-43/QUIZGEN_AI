from reportlab.pdfgen import canvas
import requests
import json
import os

# Create a VALID dummy PDF
c = canvas.Canvas("test_valid.pdf")
c.drawString(100, 750, "This is a test PDF for quiz generation.")
c.drawString(100, 730, "The capital of France is Paris.")
c.drawString(100, 710, "Photosynthesis is the process by which plants make food.")
c.save()

url = "http://localhost:8000/generate-quiz"
files = {'file': ('test_valid.pdf', open('test_valid.pdf', 'rb'), 'application/pdf')}
# mode=detailed forces more questions, rapid is fewer. Use rapid to be fast.
data = {'mode': 'rapid', 'difficulty': 'medium', 'quiz_type': 'quiz'}

try:
    print("Sending request with valid PDF...")
    response = requests.post(url, files=files, data=data)
    print(f"Status Code: {response.status_code}")
    print(f"Response: {response.text}")
except Exception as e:
    print(f"Request failed: {e}")
