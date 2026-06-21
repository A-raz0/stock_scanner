import os
import re
import json
import sys
from datetime import datetime, timedelta
import requests
from dotenv import load_dotenv

load_dotenv()

ntfyServer = os.environ.get("NTFY_SERVER", "https://ntfy.sh").rstrip("/")
ntfy_topic = os.environ.get("NTFY_TOPIC", "political-stock-alerts")
ntfyToken = os.environ.get("NTFY_TOKEN", "")
FinnhubKey = os.environ.get("FINNHUB_KEY", "")
halal_KEY = os.environ.get("HALAL_KEY", "")
seenFile = os.environ.get("SEEN_FILE", os.path.expanduser("~/.political_stock_seen.json"))
lookbackHours = int(os.environ.get("LOOKBACK_HOURS", "24"))

figures = [f.strip() for f in os.environ.get("FIGURES", "Trump,Elon Musk,Pelosi").split(",") if f.strip()]

endorseTerms = ["praise", "praised", "backs", "backing", "endorse", "endorsed", "loves",
    "great company", "invest", "invested", "investing", "buying", "bought", "stake",
    "should buy", "fantastic", "incredible company", "shares in", "truth social",
    "favorite", "bullish"]

stopWords = {"Trump", "Donald", "Elon", "Musk", "Pelosi", "Nancy", "President", "United",
    "States", "America", "American", "White", "House", "Wall", "Street", "Republican",
    "Democrat", "Senate", "Congress", "Reuters", "Bloomberg", "CNBC", "The", "This",
    "That", "Truth", "Social", "New", "York", "Monday", "Tuesday", "Wednesday",
    "Thursday", "Friday"}

candidateRe = re.compile(r"\b([A-Z][A-Za-z0-9&.\-]+(?:\s+[A-Z][A-Za-z0-9&.\-]+){0,2})\b")


def loadSeen():
    try:
        with open(seenFile) as f:
            return set(json.load(f))
    except:
        return set()


def save_seen(seen):
    try:
        with open(seenFile, "w") as f:
            json.dump(list(seen), f)
    except Exception as e:
        print("could not save seen file", e)


def getNews():
    if not FinnhubKey:
        sys.exit("FINNHUB_KEY is not set")
    arts = []
    for cat in ("general", "merger"):
        try:
            r = requests.get("https://finnhub.io/api/v1/news",
                params={"category": cat, "token": FinnhubKey}, timeout=15)
            if r.ok:
                arts += r.json()
        except Exception as e:
            print("news fetch failed", cat, e)
    cutoff = (datetime.utcnow() - timedelta(hours=lookbackHours)).timestamp()
    return [a for a in arts if a.get("datetime", 0) >= cutoff]


def checkMatch(text):
    t = text.lower()
    fig = None
    for f in figures:
        if f.lower() in t:
            fig = f
            break
    if not fig:
        return None
    for term in endorseTerms:
        if term in t:
            return fig
    return None


def extractCompanies(text):
    out = set()
    for m in candidateRe.finditer(text or ""):
        phrase = m.group(1).strip()
        if len(phrase) < 3:
            continue
        bad = False
        for w in phrase.split():
            if w in stopWords:
                bad = True
        if bad == False:
            out.add(phrase)
    return out


def resolveTicker(name):
    try:
        r = requests.get("https://query2.finance.yahoo.com/v1/finance/search",
            params={"q": name, "quotesCount": 1, "newsCount": 0},
            headers={"User-Agent": "Mozilla/5.0"}, timeout=10)
        for q in r.json().get("quotes", []):
            if q.get("quoteType") == "EQUITY" and q.get("symbol"):
                return q["symbol"], q.get("shortname", name)
    except:
        pass
    return None, None


def halalStatus(ticker):
    if not halal_KEY:
        return "Halal: not checked"
    try:
        r = requests.post("https://api.halalterminal.com/api/screen/" + ticker,
            headers={"X-API-Key": halal_KEY}, timeout=15)
        if r.ok:
            status = r.json().get("overall_status", "UNKNOWN")
            labels = {"COMPLIANT": "HALAL", "NON_COMPLIANT": "NOT halal",
                "NON-COMPLIANT": "NOT halal", "QUESTIONABLE": "Doubtful"}
            return "Halal: " + labels.get(status, status)
    except:
        pass
    return "Halal: check failed - verify in Zoya/Musaffa"


def sendNotif(ticker, name, figure, url, halal):
    body = name + " (" + ticker + ")\n" + halal + "\n" + figure + " mention - read: " + url + "\nDouble-check: zoya.finance / musaffa.com"
    headers = {"Title": ticker + " - " + figure, "Tags": "chart_with_upwards_trend", "Click": url}
    if ntfyToken:
        headers["Authorization"] = "Bearer " + ntfyToken
    try:
        requests.post(ntfyServer + "/" + ntfy_topic, data=body.encode("utf-8"), headers=headers, timeout=10)
        print("notified:", ticker, figure)
    except Exception as e:
        print("notify failed", ticker, e)


def main():
    seen = loadSeen()
    newSeen = set(seen)
    hits = 0
    for a in getNews():
        url = a.get("url", "")
        if not url or url in seen:
            continue
        text = a.get("headline", "") + " " + a.get("summary", "")
        fig = checkMatch(text)
        if not fig:
            continue
        for comp in extractCompanies(text):
            tkr, nm = resolveTicker(comp)
            if tkr:
                sendNotif(tkr, nm, fig, url, halalStatus(tkr))
                newSeen.add(url)
                hits += 1
                break
    save_seen(newSeen)
    print("Scan complete.", hits, "new alerts")


if __name__ == "__main__":
    main()
