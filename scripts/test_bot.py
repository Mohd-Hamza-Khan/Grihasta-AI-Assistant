import json
import requests

def test_examples():
    url = "http://localhost:8000/chat"
    with open("practice_examples.json", "r", encoding="utf-8") as f:
        examples = json.load(f)

    print(f"Loaded {len(examples)} practice examples for testing.")

    passed = 0
    total = len(examples)

    for ex in examples[:5]: # Test first 5 examples as smoke test
        payload = {
            "session_id": ex["session_id"],
            "turn": ex["turn"],
            "message": ex["message"]
        }
        print(f"\nTest #{ex['no']} [Session {ex['session_id']} Turn {ex['turn']}]")
        print(f"User: {ex['message']}")
        print(f"Expected: {ex['expected_answer']}")
        try:
            resp = requests.post(url, json=payload, timeout=10)
            if resp.status_code == 200:
                data = resp.json()
                print(f"Bot Answer: {data.get('answer')}")
                print(f"Handoff: {data.get('handoff')} (Expected: {ex['handoff']})")
            else:
                print(f"HTTP Error: {resp.status_code}")
        except Exception as e:
            print(f"Request failed: {e}")

if __name__ == "__main__":
    test_examples()
