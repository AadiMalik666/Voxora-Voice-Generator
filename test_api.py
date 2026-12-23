import urllib.request
import json

try:
    # Test root endpoint
    with urllib.request.urlopen('http://127.0.0.1:8000/') as response:
        data = json.loads(response.read())
        print(f"✓ API Status: Running")
        print(f"✓ Characters Available: {data.get('characters_available')}")
        print(f"✓ Languages Available: {data.get('languages_available')}")
        
    # Test characters endpoint
    with urllib.request.urlopen('http://127.0.0.1:8000/characters') as response:
        data = json.loads(response.read())
        print(f"✓ Total Characters Loaded: {data.get('total')}")
        if data.get('characters'):
            print(f"  Sample: {data['characters'][0]['name']}, {data['characters'][1]['name']}, {data['characters'][2]['name']}")
        
    # Test languages endpoint
    with urllib.request.urlopen('http://127.0.0.1:8000/languages') as response:
        data = json.loads(response.read())
        print(f"✓ Total Languages Loaded: {data.get('total')}")
        if data.get('languages'):
            langs = data['languages'][:5]
            print(f"  Sample: {', '.join([l['name'] for l in langs])}")
            
except Exception as e:
    print(f"Error: {e}")
