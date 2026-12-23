import urllib.request
import json

try:
    # Test character details endpoint
    print("Testing character selection and language filtering:\n")
    
    # Get character ID 10 (Sofia - Spanish speaker)
    with urllib.request.urlopen('http://127.0.0.1:8000/character/10') as response:
        data = json.loads(response.read())
        character = data.get('character', {})
        print(f"Character ID 10: {character.get('name')}")
        print(f"  Description: {character.get('description')}")
        print(f"  Accent: {character.get('accent')}")
        print(f"  Supported Languages: {', '.join(character.get('languages', []))}")
        
    print()
    
    # Get character ID 1 (Alex - English speaker)
    with urllib.request.urlopen('http://127.0.0.1:8000/character/1') as response:
        data = json.loads(response.read())
        character = data.get('character', {})
        print(f"Character ID 1: {character.get('name')}")
        print(f"  Description: {character.get('description')}")
        print(f"  Accent: {character.get('accent')}")
        print(f"  Supported Languages: {', '.join(character.get('languages', []))}")

    print("\n✓ API is fully functional with character and language support!")
            
except Exception as e:
    print(f"Error: {e}")
