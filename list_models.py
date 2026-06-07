import google.generativeai as genai
import os
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

def list_available_models():
    """Lists the available Gemini models for the configured API key."""
    try:
        # Configure the genai library with the API key
        api_key = os.environ.get("GOOGLE_API_KEY")
        if not api_key:
            print("Error: GOOGLE_API_KEY not found in .env file or environment variables.")
            return

        genai.configure(api_key=api_key)

        print("--- Available Gemini Models ---")
        print("Models that support the 'generateContent' method:")
        print("---------------------------------")
        for model in genai.list_models():
            # Check if the model supports the "generateContent" method
            if 'generateContent' in model.supported_generation_methods:
                print(model.name)
        print("---------------------------------")

    except Exception as e:
        print(f"An error occurred: {e}")
        print("Please ensure your GOOGLE_API_KEY is correct and has the necessary permissions.")

if __name__ == "__main__":
    list_available_models()
