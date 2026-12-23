#!/usr/bin/env python
"""Test voice cloning with witches model"""

import asyncio
import aiohttp
import json

async def test_voice_generation():
    url = 'http://127.0.0.1:8000/generate'
    data = {
        'text': 'Witches are powerful women who use ancient spells and magic',
        'language': 'en',
        'trained_model': 'witches'
    }
    
    print("Testing voice cloning with witches model...")
    print(f"URL: {url}")
    print(f"Data: {json.dumps(data, indent=2)}")
    
    try:
        async with aiohttp.ClientSession() as session:
            async with session.post(url, data=data) as response:
                print(f'\nResponse Status: {response.status}')
                
                if response.status == 200:
                    content = await response.read()
                    with open('test_witches_cloned.mp3', 'wb') as f:
                        f.write(content)
                    print(f'✓ Generated audio saved: test_witches_cloned.mp3 ({len(content)} bytes)')
                    
                    # Print response headers
                    print(f'\nResponse Headers:')
                    for key, value in response.headers.items():
                        if key.startswith('X-'):
                            print(f'  {key}: {value}')
                else:
                    text = await response.text()
                    print(f'Error: {text}')
                    
    except Exception as e:
        print(f'Exception: {e}')

if __name__ == '__main__':
    asyncio.run(test_voice_generation())
