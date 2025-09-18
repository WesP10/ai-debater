#!/usr/bin/env python3

import os
from dotenv import load_dotenv
import json

print("Loading environment...")
load_dotenv()

print("Checking API key...")
api_key = os.getenv('GOOGLE_API_KEY')
print(f"API key exists: {bool(api_key)}")

print("Testing direct Google GenerativeAI...")
try:
    import google.generativeai as genai
    
    genai.configure(api_key=api_key)
    
    # Create model
    model = genai.GenerativeModel('gemini-1.5-flash')
    
    # Test simple prompt
    response = model.generate_content("Say exactly: HELLO")
    print(f"Simple response: {response.text}")
    
    # Test JSON prompt
    json_prompt = """Return a JSON object with this exact structure:
{
    "agent_a_role": "Pro Technology",
    "agent_b_role": "Pro Privacy", 
    "agent_a_prompt": "You argue for technological advancement",
    "agent_b_prompt": "You argue for privacy protection"
}"""
    
    json_response = model.generate_content(json_prompt)
    print(f"JSON response: {json_response.text}")
    
    # Try to parse it
    parsed = json.loads(json_response.text)
    print(f"Parsed successfully: {parsed}")
    
except Exception as e:
    print(f"Error: {e}")
    import traceback
    print(f"Traceback: {traceback.format_exc()}")

print("Test complete!")
