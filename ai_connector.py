import google.generativeai as genai
import json
import os
from dotenv import load_dotenv

load_dotenv()

API_KEY = os.getenv('GEMINI_API_KEY')

print(f"DEBUG: API Key loaded in connector: {API_KEY is not None}")

model = None
if not API_KEY:
    print("AI Connector Error: The 'GEMINI_API_KEY' environment variable is not set.")
else:
    try:
        genai.configure(api_key=API_KEY)
        model = genai.GenerativeModel('gemini-1.5-flash')
    except Exception as e:
        print(f"AI Connector Error: Failed to configure Gemini. Please check your API key. Details: {e}")

def generate_project_summary(context_content: str, file_tree: str) -> dict:
    # This function remains the same
    if not model:
        return {"title": "Analysis Failed", "summary": "AI model is not available.", "features": []}
    prompt = f"""
    You are an expert software project analyst. Analyze the provided project context.
    Based on this, generate a structured overview in a single, raw, valid JSON object with the keys "title", "summary", and "features".
    CRITICAL: Your entire response must be ONLY the JSON object. Do not include any other text or markdown.

    Project Context:
    ---
    {context_content[:4000]}
    ---
    File Structure:
    ---
    {file_tree}
    ---
    """
    try:
        response = model.generate_content(prompt)
        print("--- Raw AI Response for Project Summary ---")
        print(response.text)
        print("-----------------------------------------")
        json_text = response.text.strip().replace("```json", "").replace("```", "")
        return json.loads(json_text)
    except Exception as e:
        print(f"   [AI Error] Could not generate or parse project summary JSON: {e}")
        return {"title": "AI Analysis Error", "summary": "Failed to generate summary.", "features": []}

def get_library_descriptions_batch(library_names: list, language: str) -> dict:
    # This function remains the same
    if not model or not library_names:
        return {}
    libs_str = ", ".join(f'"{lib}"' for lib in library_names)
    prompt = f"""
    For the following list of {language} libraries, provide a one-sentence description for each: [{libs_str}].
    Return a single, raw, valid JSON object where each key is a library name and the value is its description.
    CRITICAL: Your entire response must be ONLY the JSON object. Do not include any other text or markdown.
    """
    try:
        response = model.generate_content(prompt)
        print("--- Raw AI Response for Library Descriptions ---")
        print(response.text)
        print("---------------------------------------------")
        json_text = response.text.strip().replace("```json", "").replace("```", "")
        descriptions = json.loads(json_text)
        for lib in library_names:
            if lib not in descriptions:
                descriptions[lib] = "AI description could not be generated for this library."
        return descriptions
    except Exception as e:
        print(f"   [AI Error] Could not get batch library descriptions: {e}")
        return {lib: "Failed to get AI library description due to an error." for lib in library_names}

# --- REWRITTEN AI-POWERED FALLBACK ---
def infer_system_requirements(code_snippets: str) -> dict:
    """Infers system requirements from a string of concatenated source code snippets."""
    if not model or not code_snippets:
        return {}

    prompt = f"""
    You are an expert polyglot software engineer. Analyze the following source code snippets taken from a project.
    Based on the import statements and code patterns, determine the primary programming language and list the key libraries or frameworks being used.

    The output MUST be a single, raw, valid JSON object with the following keys:
    - "language": A string for the main programming language (e.g., "Java", "Python", "Go").
    - "dependencies": A JSON array of strings listing the names of the key libraries and frameworks identified.

    CRITICAL: Your entire response must be ONLY the JSON object. Do not include any other text or markdown.

    Source Code Snippets:
    ---
    {code_snippets[:8000]} 
    ---
    """
    try:
        response = model.generate_content(prompt)
        print("--- Raw AI Response for Inferred Requirements ---")
        print(response.text)
        print("---------------------------------------------")
        json_text = response.text.strip().replace("```json", "").replace("```", "")
        return json.loads(json_text)
    except Exception as e:
        print(f"   [AI Error] Could not infer system requirements from source code: {e}")
        return {}