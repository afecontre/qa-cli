import requests, base64
variantes = {
    "recto + utf-8":    ("19'9XBpy/m££", "utf-8"),
    "recto + latin-1":  ("19'9XBpy/m££", "latin-1"),
    "curvo + utf-8":    ("19\u20199XBpy/m££", "utf-8"),
    "curvo + latin-1":  ("19\u20199XBpy/m££", "latin-1"),
}
for nombre, (pw, enc) in variantes.items():
    t = base64.b64encode(("qa_usr:" + pw).encode(enc)).decode()
    r = requests.get("https://exotic-cobalt-camel.rmq2.cloudamqp.com/api/whoami",
                     headers={"Authorization": "Basic " + t}, timeout=15)
    print(f"{nombre:18} -> {r.status_code}")
