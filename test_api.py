import os
import time
from dotenv import load_dotenv
import google.generativeai as genai

load_dotenv()

genai.configure(api_key=os.getenv("GEMINI_API_KEY"))

models = [
    "gemini-2.5-flash-lite",
    "gemini-2.5-flash",
    "gemini-3.1-flash-lite",
    "gemini-3.5-flash-lite"
]

for model_name in models:
    print(f"\nTesting: {model_name}")

    try:
        start = time.perf_counter()

        model = genai.GenerativeModel(model_name)

        response = model.generate_content(
            "Explain Python in one sentence.",
            request_options={
                "timeout": 15,
                "retry": None
            }
        )

        elapsed = time.perf_counter() - start

        print("SUCCESS!")
        print("Response:", response.text)
        print(f"Response time: {elapsed:.2f} seconds")
        print(f"Recommended model: {model_name}")

        break

    except Exception as e:
        print("FAILED:", type(e).__name__)
else:
    print("No tested model returned an answer.")