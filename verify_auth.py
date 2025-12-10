import requests
import sys

BASE_URL = "http://localhost:8000"

def test_auth_flow():
    username = "testuser_verify"
    password = "testpassword"

    print(f"Testing auth flow for user: {username}")

    # 1. Register
    print("\n1. Registering...")
    response = requests.post(f"{BASE_URL}/register", json={"username": username, "password": password})
    if response.status_code == 200:
        print("Registration successful")
    elif response.status_code == 400 and "already registered" in response.text:
        print("User already registered (expected if running multiple times)")
    else:
        print(f"Registration failed: {response.text}")
        sys.exit(1)

    # 2. Login
    print("\n2. Logging in...")
    response = requests.post(f"{BASE_URL}/token", data={"username": username, "password": password})
    if response.status_code == 200:
        token_data = response.json()
        access_token = token_data["access_token"]
        print("Login successful, token received")
    else:
        print(f"Login failed: {response.text}")
        sys.exit(1)

    headers = {"Authorization": f"Bearer {access_token}"}

    # 3. Submit Score
    print("\n3. Submitting Score...")
    score_data = {"score": 8, "total_questions": 10}
    response = requests.post(f"{BASE_URL}/submit-score", json=score_data, headers=headers)
    if response.status_code == 200:
        print("Score submitted successfully")
    else:
        print(f"Score submission failed: {response.text}")
        sys.exit(1)

    # 4. Get Scores
    print("\n4. Fetching Scores...")
    response = requests.get(f"{BASE_URL}/my-scores", headers=headers)
    if response.status_code == 200:
        scores = response.json()
        print(f"Scores fetched: {len(scores)}")
        if len(scores) > 0:
            print(f"Latest score: {scores[0]}")
    else:
        print(f"Fetching scores failed: {response.text}")
        sys.exit(1)

    print("\nVerification Complete: All steps passed.")

if __name__ == "__main__":
    try:
        test_auth_flow()
    except requests.exceptions.ConnectionError:
        print("Error: Could not connect to the server. Make sure main.py is running.")
