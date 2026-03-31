import streamlit as st
import json
import datetime
import pandas as pd

from data import (
    fetch_nifty,
    fetch_pcr,
    fetch_sentiment,
    fetch_oi_strength,
    fetch_fii_dii,
    detect_regime,
    fetch_volume,
    detect_momentum
)

# ---------------- LOAD WEIGHTS ----------------

def load_weights():
    try:
        with open("weights.json", "r") as f:
            return json.load(f)
    except:
        return {
            "pcr":1,"internal":1,"sentiment":1,
            "oi":1,"fii":1,"regime":1,"momentum":1
        }

weights = load_weights()

# ---------------- TITLE ----------------

st.title("📊 NIFTY Trading Dashboard")

# ---------------- FETCH DATA ----------------

adv, dec, internal = fetch_nifty()
pcr = fetch_pcr()
sent = fetch_sentiment()

if internal == 0:
    internal = 0.5

if pcr == 0:
    pcr = 1

@st.cache_data(ttl=60)
def get_oi():
    return fetch_oi_strength()

max_call, max_put = get_oi()

fii, dii = fetch_fii_dii()
regime = detect_regime(internal, pcr)

volume = fetch_volume()
momentum = detect_momentum(internal, pcr)

# ---------------- DISPLAY ----------------

col1, col2 = st.columns(2)
col1.metric("Advancing Stocks", adv)
col2.metric("Declining Stocks", dec)

st.metric("Internal Strength", internal)
st.metric("PCR", pcr)
st.metric("Sentiment Score", sent)

if max_call == 0 and max_put == 0:
    st.warning("⚠️ OI Data Not Available (NSE blocked)")
else:
    st.metric("Max Call OI (Resistance)", max_call)
    st.metric("Max Put OI (Support)", max_put)

st.metric("FII Net Flow", fii)
st.metric("DII Net Flow", dii)

st.subheader(f"Market Regime: {regime}")
st.metric("Total Market Volume", volume)
st.subheader(f"Momentum: {momentum}")

# ---------------- DECISION ENGINE ----------------

score = 0

# PCR
if pcr > 1.2:
    score += weights["pcr"]
elif pcr < 0.8:
    score -= weights["pcr"]

# Internal
if internal < 0.3:
    score -= weights["internal"]
elif internal < 0.45:
    score += weights["internal"]
elif internal > 0.6:
    score -= weights["internal"]

# Sentiment
if sent < 0:
    score += weights["sentiment"]
elif sent > 0:
    score -= weights["sentiment"]

# OI
if max_call != 0 and max_put != 0:
    if max_call > max_put:
        score += weights["oi"]
    else:
        score -= weights["oi"]

# FII
if fii < 0:
    score += weights["fii"]
elif fii > 0:
    score -= weights["fii"]

# Regime
if regime == "SIDEWAYS":
    score += weights["regime"]
elif regime == "TRENDING UP":
    score -= weights["regime"]

# Momentum
if momentum == "WEAK / SIDEWAYS":
    score += weights["momentum"]
elif momentum == "STRONG UP":
    score -= weights["momentum"]

confidence = abs(score)

# ---------------- OUTPUT ----------------

st.subheader("🎯 Trade Decision")

if score >= 2:
    st.success("✅ SELL CALL (Good Setup)")
    st.write("Suggested: OTM Call (~₹20 premium)")
    st.write("Stop Loss: ₹40")
    st.write("Target: ₹5–6")

elif score == 1:
    st.warning("⚠️ SELL WITH CAUTION")
    st.write("Reduce position size")

else:
    st.error("❌ AVOID TRADE")

st.write(f"Confidence Score: {confidence}/6")

# ---------------- SMART ALERTS ----------------

st.subheader("🚨 Smart Alerts")

if score >= 3:
    st.success("🔥 Strong Call Selling Opportunity")
elif score <= -2:
    st.error("⚠️ Strong Bullish Momentum — Avoid Call Selling")
elif regime == "SIDEWAYS" and momentum == "WEAK / SIDEWAYS":
    st.info("📊 Ideal Range Market for Option Selling")
elif fii < 0 and internal < 0.4:
    st.warning("💰 FII Selling + Weak Market — Good for Calls")
else:
    st.write("No strong alert currently")

# ---------------- COMMENTARY ----------------

st.subheader("🧠 AI Market Commentary")

commentary = []

if internal < 0.4:
    commentary.append("Market breadth is weak.")
if pcr > 1:
    commentary.append("Put writing indicates support.")
if fii < 0:
    commentary.append("FII are selling.")
if momentum == "STRONG UP":
    commentary.append("Strong upward momentum.")
if regime == "SIDEWAYS":
    commentary.append("Market is range-bound.")

if len(commentary) == 0:
    commentary.append("Market is neutral.")

for line in commentary:
    st.write("• " + line)

# ---------------- DAILY REPORT ----------------

st.subheader("📘 Daily AI Market Report")

report = f"""
Internal: {internal}
PCR: {pcr}
Sentiment: {sent}
FII: {fii}
Regime: {regime}
Momentum: {momentum}
"""

st.text(report)

# ---------------- LEARNING SYSTEM ----------------

st.subheader("📊 Outcome Feedback")

actual = st.selectbox(
    "What actually happened?",
    ["Select", "Market Fell", "Market Rose", "Sideways"]
)

def log_outcome(score, actual):
    prediction = "Neutral"
    if score >= 2:
        prediction = "Fall"
    elif score <= -2:
        prediction = "Rise"

    with open("performance_log.txt", "a") as f:
        f.write(f"{datetime.datetime.now()} | Pred:{prediction} | Actual:{actual}\n")

if actual != "Select":
    log_outcome(score, actual)

# ---------------- PERFORMANCE ----------------

def analyze_performance():
    try:
        with open("performance_log.txt", "r") as f:
            lines = f.readlines()

        total = len(lines)
        correct = 0

        for line in lines:
            if "Pred:Fall" in line and "Fell" in line:
                correct += 1
            elif "Pred:Rise" in line and "Rose" in line:
                correct += 1

        accuracy = round((correct / total) * 100, 2) if total > 0 else 0
        return accuracy, total

    except:
        return 0, 0

acc, total = analyze_performance()

st.subheader("📈 Trade Performance")
st.metric("Win Rate (%)", acc)
st.write(f"Total Trades Evaluated: {total}")

# ---------------- WEIGHT TRACKING ----------------

def log_weights(weights):
    with open("weights_log.txt", "a") as f:
        f.write(f"{datetime.datetime.now()} | {weights}\n")

log_weights(weights)

def show_weight_chart():
    try:
        with open("weights_log.txt", "r") as f:
            lines = f.readlines()

        data = []
        for line in lines:
            parts = line.split("|")
            if len(parts) > 1:
                data.append(eval(parts[1].strip()))

        df = pd.DataFrame(data)
        st.subheader("📊 Weight Evolution")
        st.line_chart(df)

    except:
        st.write("Not enough data yet")

show_weight_chart()

# ---------------- DISPLAY WEIGHTS ----------------

st.subheader("⚙️ Model Weights")
st.json(weights)
