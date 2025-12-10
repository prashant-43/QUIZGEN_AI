import requests

url = 'http://localhost:8000/generate-quiz'
files = {'file': open('test.pdf', 'rb')}
data = {'mode': 'rapid', 'difficulty': 'medium', 'quiz_type': 'flashcards'}

try:
    response = requests.post(url, files=files, data=data)
    print(f"Status Code: {response.status_code}")
    if response.status_code == 200:
        json_data = response.json()
        print(f"Number of cards: {len(json_data['questions'])}")
        first_card = json_data['questions'][0]
        print("First card Front:", first_card['question'])
        print("First card Back:", first_card['answer'])
    else:
        print(f"Response: {response.text}")
except Exception as e:
    print(f"Error: {e}")
