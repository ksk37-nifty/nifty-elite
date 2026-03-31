import requests
import feedparser
import time

HEADERS = {
    "User-Agent": "Mozilla/5.0",
    "Accept-Language": "en-US,en;q=0.9",
}


def get_session():
    s = requests.Session()
    s.get("https://www.nseindia.com", headers=HEADERS)
    return s


# ---------------- NIFTY BREADTH ----------------
def fetch_nifty():
    try:
        s = get_session()
        url = "https://www.nseindia.com/api/equity-stockIndices?index=NIFTY%2050"
        data = s.get(url, headers=HEADERS).json()

        stocks = data["data"]

        adv = sum(1 for s in stocks if s["pChange"] > 0)
        dec = sum(1 for s in stocks if s["pChange"] < 0)

        internal = round(adv / (adv + dec), 2) if (adv + dec) else 0

        return adv, dec, internal

    except:
        return 0, 0, 0


# ---------------- PCR ----------------
def fetch_pcr():

    try:
        s = get_session()
        url = "https://www.nseindia.com/api/option-chain-indices?symbol=NIFTY"
        data = s.get(url, headers=HEADERS).json()

        call, put = 0, 0

        for d in data['records']['data']:
            if 'CE' in d and 'PE' in d:
                call += d['CE'].get('openInterest', 0)
                put += d['PE'].get('openInterest', 0)

        if call > 0:
            return round(put / call, 2)

    except:
        pass

    # 🔄 FALLBACK (safe neutral)
    return 1

def fallback_market_strength():

    # Simple proxy fallback if data missing
    # (we will improve later with real API)

    return 0.5


# ---------------- SENTIMENT ----------------
def fetch_sentiment():
    feeds = [
        "https://www.moneycontrol.com/rss/MCtopnews.xml",
        "https://economictimes.indiatimes.com/markets/rssfeeds/1977021501.cms",
        "https://www.reuters.com/markets/rss"
    ]

    score = 0

    for url in feeds:
        feed = feedparser.parse(url)

        for e in feed.entries[:5]:
            t = e.title.lower()

            if any(w in t for w in ["gain", "rise", "surge"]):
                score += 1
            if any(w in t for w in ["fall", "drop", "loss"]):
                score -= 1

    return round(score / 15, 2)


# ---------------- OI STRENGTH (RETRY + FALLBACK) ----------------

def fetch_oi_strength():

    url = "https://www.nseindia.com/api/option-chain-indices?symbol=NIFTY"

    for attempt in range(3):
        try:
            s = get_session()
            data = s.get(url, headers=HEADERS).json()

            call_oi = {}
            put_oi = {}

            for d in data['records']['data']:
                strike = d['strikePrice']

                if 'CE' in d and d['CE']:
                    call_oi[strike] = d['CE'].get('openInterest', 0)

                if 'PE' in d and d['PE']:
                    put_oi[strike] = d['PE'].get('openInterest', 0)

            if call_oi and put_oi:
                max_call = max(call_oi, key=call_oi.get)
                max_put = max(put_oi, key=put_oi.get)
                return max_call, max_put

        except:
            time.sleep(1)

    return 0, 0


def fetch_fii_dii():

    try:
        url = "https://www.nseindia.com/api/fiidiiTradeReact"
        s = get_session()
        data = s.get(url, headers=HEADERS).json()

        records = data['data']

        fii = records[-1]['fiiNet']
        dii = records[-1]['diiNet']

        return fii, dii

    except:
        return 0, 0

def detect_regime(internal, pcr):

    if internal > 0.6 and pcr < 1:
        return "TRENDING UP"

    elif internal < 0.4 and pcr > 1:
        return "TRENDING DOWN"

    else:
        return "SIDEWAYS"


def fetch_volume():

    try:
        s = get_session()
        url = "https://www.nseindia.com/api/equity-stockIndices?index=NIFTY%2050"
        data = s.get(url, headers=HEADERS).json()

        stocks = data["data"]

        total_volume = sum(s.get("totalTradedVolume", 0) for s in stocks)

        return total_volume

    except:
        return 0


def detect_momentum(internal, pcr):

    if internal > 0.6 and pcr < 1:
        return "STRONG UP"

    elif internal < 0.4 and pcr > 1:
        return "STRONG DOWN"

    else:
        return "WEAK / SIDEWAYS"
