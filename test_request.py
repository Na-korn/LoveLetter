import requests
url = "http://localhost:8000"
data = {
    "title": "รักนะ",
    "body": "จาก นะ"
}
response = requests.get(url)
print(response.status_code)
print(response.json())