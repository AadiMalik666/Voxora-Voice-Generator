#!/usr/bin/env python
"""Test the train endpoint"""

import requests
import json

url = 'http://127.0.0.1:8000/train'
data = {
    'model_name': 'witches',
    'speaker_name': 'witch_trainer',
    'model_type': 'xtts'
}

print(f"Testing: {url}")
print(f"Data: {data}\n")

try:
    response = requests.post(url, data=data)
    print(f"Status Code: {response.status_code}")
    print(f"Response:")
    try:
        print(json.dumps(response.json(), indent=2))
    except:
        print(response.text)
except Exception as e:
    print(f"Error: {e}")
    import traceback
    traceback.print_exc()
