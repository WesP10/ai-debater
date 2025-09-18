#!/usr/bin/env python3

import os
from dotenv import load_dotenv

print("Loading environment...")
load_dotenv()

print("Checking API key...")
api_key = os.getenv('GOOGLE_API_KEY')
print(f"API key exists: {bool(api_key)}")
print(f"API key starts with: {api_key[:10] if api_key else 'None'}")

print("Importing LangChain...")
try:
    from langchain_google_genai import GoogleGenerativeAI
    print("Import successful!")
except Exception as e:
    print(f"Import failed: {e}")
    exit(1)

print("Creating LLM instance...")
try:
    llm = GoogleGenerativeAI(
        model="gemini-1.5-flash",
        google_api_key=api_key,
        temperature=0.7
    )
    print("LLM instance created successfully!")
except Exception as e:
    print(f"LLM creation failed: {e}")
    exit(1)

print("Testing simple invoke...")
try:
    response = llm.invoke("Say exactly: HELLO")
    print(f"Response: {response}")
    print(f"Response type: {type(response)}")
except Exception as e:
    print(f"Invoke failed: {e}")
    import traceback
    print(f"Full traceback: {traceback.format_exc()}")

print("Test complete!")
