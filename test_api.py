import requests
import os

api_key = "AIzaSyATLvhXpKcwZXoAU_EwFHJ9iohYOH7rO4s"
url = f"https://generativelanguage.googleapis.com/v1beta/models?key={api_key}"

r = requests.get(url)
print(r.status_code)
if r.status_code == 200:
    models = r.json().get('models', [])
    for m in models:
        print(m.get('name'))
else:
    print(r.text)
