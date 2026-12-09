import time

last_call_time = 0
search_cache = {}
from flask import Flask, render_template, request, jsonify
import requests, re
from urllib.parse import urlparse

app = Flask(__name__)

GDELT_URL = "https://api.gdeltproject.org/api/v2/doc/doc"

def clean_claim(text):
    text = re.sub(r"https?://\S+", " ", text)
    text = re.sub(r"\s+", " ", text).strip()
    return text[:500]
STOP_WORDS = {"the", "is", "a", "an", "of", "to", "for", "this", "are", "and",
              "in", "be", "it", "officially", "confirmed", "announcement",
              "providing", "eligible", "that", "was", "will","year", "years", "did", "does", "has", "have", "true", "fake", "news",
"claim", "really", "who", "what", "when", "which", "with", "from", "on","says", "said", "say", "claims", "reports", "about"}

def build_query(claim):
    words = [w.strip("?.,!\"'") for w in claim.split()]
    keywords = [w for w in words if w.lower() not in STOP_WORDS and len(w) > 2]
    keywords = [w for w in keywords if not w.isdigit()]
    return " ".join(keywords[:6])

from datetime import datetime

def format_date(raw):
    try:
        return datetime.strptime(raw, "%Y%m%dT%H%M%SZ").strftime("%d %b %Y")
    except ValueError:
        return raw

def search_evidence(claim):
    # GDELT is used to discover related news articles, not to prove a claim true or false.
    global last_call_time

    query = build_query(claim)
    print("SEARCH QUERY:", query)

    # Reuse old result if we already searched this
    if query in search_cache:
        return search_cache[query], None

    params = {
        "query": query,
        "mode": "ArtList",
        "format": "json",
        "maxrecords": 10,
        "sort": "HybridRel"
    }
        # If the claim mentions a year (like 2025), search that whole year
    params["timespan"] = "12months"
    

    # Try up to 3 times
    for attempt in range(5):

        # GDELT allows only 1 request every 5 seconds
        seconds_since_last = time.time() - last_call_time
        if seconds_since_last < 5.5:
            time.sleep(5.5 - seconds_since_last)
        last_call_time = time.time()

        try:
            response = requests.get(
                GDELT_URL,
                params=params,
                timeout=60,
                headers={"User-Agent": "TruthCheckAI/1.0"}
            )
        except requests.RequestException as e:
            return [], f"Could not connect to the news search: {e}"

        if response.status_code == 429:
            print(f"GDELT rate limit, waiting... (try {attempt + 1} of 3)")
            time.sleep(6 * (attempt + 1))
            continue

        print("GDELT STATUS:", response.status_code)
        print("GDELT RESPONSE:", response.text[:500])

        try:
            response.encoding = "utf-8"
            payload = response.json()
        except ValueError:
            return [], "News search returned an error: " + response.text[:200]

        articles = []
        for item in payload.get("articles", []):
            articles.append({
                "title": item.get("title", "Untitled article"),
                "url": item.get("url", ""),
                "domain": item.get("domain", ""),
                "date": format_date(item.get("seendate", "")),
                "language": item.get("language", "")
            })

                    # If nothing was found, try again with fewer words
        if not articles and len(params["query"].split()) > 3:
            params["query"] = " ".join(params["query"].split()[:3])
            print("No results, trying shorter query:", params["query"])
            continue

        search_cache[query] = articles
        return articles, None

    return [], "The news search is busy right now. Please wait 1 minute and try again."

    
DEBUNK_WORDS = {"fake", "false", "hoax", "misleading", "debunk", "debunked",
                "rumour", "rumor", "fabricated", "scam", "untrue"}

def analyze_claim(claim, articles):
    keywords = [w.lower() for w in build_query(claim).split()]
    if not keywords or not articles:
        return ("UNVERIFIED",
                "We could not find enough news coverage to judge this claim.")

    claim_lower = claim.lower()
    claim_is_about_fake = any(w in claim_lower for w in DEBUNK_WORDS)

    strong_matches = 0
    debunk_matches = 0

    for article in articles:
        title = article.get("title", "").lower()
        matched = sum(1 for k in keywords if k in title)
        score = matched / len(keywords)

        if score >= 0.5:
            strong_matches += 1
            if not claim_is_about_fake and any(w in title for w in DEBUNK_WORDS):
                debunk_matches += 1

    if debunk_matches >= 1:
        return ("LIKELY FALSE",
                f"{debunk_matches} related article(s) describe this as fake or misleading. "
                "Check the sources below.")
    if strong_matches >= 2:
        return ("LIKELY TRUE",
                f"{strong_matches} news articles report matching information. "
                "Check the sources below to confirm the details.")
    return ("UNVERIFIED",
            "We found some related news, but not enough matching reports to judge this claim.")
@app.route("/")
def home():
    return render_template("index.html")

@app.route("/verify", methods=["POST"])
def verify():
    data = request.get_json(silent=True) or request.form
    raw = (data.get("claim") or "").strip()
    if len(raw) < 12:
        return jsonify({"error":"Please enter a news claim with at least 12 characters."}), 400
    claim = clean_claim(raw)
    articles, error = search_evidence(claim)

    if error:
        return jsonify({
            "verdict": "SEARCH FAILED",
            "claim": claim,
            "explanation": error,
            "articles": [],
            "notice": "The news search did not complete. Please wait a minute and try again."
        })

    verdict, assessment = analyze_claim(claim, articles)

    return jsonify({
        "claim": claim,
        "verdict": verdict,
        "explanation": assessment,
        "articles": articles,
        "notice": "This prototype discovers related news coverage. It does not independently authenticate claims."
    })

if __name__ == "__main__":
    app.run(debug=True)
