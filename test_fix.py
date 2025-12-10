import json

def parse_response(text):
    print(f"Testing text: {text}")
    response_text = text.strip()
    # Remove markdown code blocks if present
    if response_text.startswith("```json"):
        response_text = response_text[7:]
    if response_text.startswith("```"):
        response_text = response_text[3:]
    if response_text.endswith("```"):
        response_text = response_text[:-3]
    
    try:
        data = json.loads(response_text)
        print("Success! Parsed JSON.")
        return data
    except json.JSONDecodeError as e:
        print(f"Failed to parse JSON: {e}")
        return None

def test_fix():
    # Test case 1: Clean JSON
    json_clean = '{"questions": []}'
    parse_response(json_clean)

    # Test case 2: Markdown wrapped JSON
    json_markdown = '```json\n{"questions": []}\n```'
    parse_response(json_markdown)

    # Test case 3: Markdown wrapped without json tag
    json_markdown_no_tag = '```\n{"questions": []}\n```'
    parse_response(json_markdown_no_tag)

if __name__ == "__main__":
    test_fix()
