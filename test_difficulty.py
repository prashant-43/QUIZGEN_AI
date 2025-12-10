import requests

url = 'http://localhost:8000/generate-quiz'
files = {'file': open('test.pdf', 'rb')}
data = {'mode': 'rapid', 'difficulty': 'hard'}

try:
    response = requests.post(url, files=files, data=data)
    print(f"Status Code: {response.status_code}")
    if response.status_code == 200:
        json_data = response.json()
        print(f"Number of questions: {len(json_data['questions'])}")
        print("First question sample:", json_data['questions'][0]['question'])
    else:
        print(f"Response: {response.text}")
except Exception as e:
    print(f"Error: {e}")
