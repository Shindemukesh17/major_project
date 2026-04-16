import litellm
import os

litellm.api_key = "AIzaSyATLvhXpKcwZXoAU_EwFHJ9iohYOH7rO4s" # The user's key from secrets.toml
os.environ["GEMINI_API_KEY"] = "AIzaSyATLvhXpKcwZXoAU_EwFHJ9iohYOH7rO4s"

models_to_test = [
    "gemini/gemini-1.5-flash",
    "gemini/gemini-pro",
    "gemini/gemini-1.5-pro-latest",
    "gemini/gemini-1.5-flash-latest",
]

for m in models_to_test:
    try:
        response = litellm.completion(
            model=m,
            messages=[{"role": "user", "content": "hello"}],
            api_key=os.environ["GEMINI_API_KEY"]
        )
        print(f"SUCCESS: {m}")
    except Exception as e:
        print(f"FAILED: {m} -> {e}")
