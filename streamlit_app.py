
import streamlit as st
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt

st.set_page_config(page_title="SaaS Marketing CRM Dashboard", layout="wide")

@st.cache_data
def load_data(uploaded_file):
    if uploaded_file is None:
        return pd.read_csv("sample_leads.csv")
    return pd.read_csv(uploaded_file)

st.sidebar.title("⚙️ Controls")
uploaded = st.sidebar.file_uploader("Upload leads CSV (optional)", type=["csv"])
df = load_data(uploaded)

st.title("📈 SaaS Marketing CRM Dashboard")

# ---------------- Sidebar: Lead Scoring Weights ----------------
st.sidebar.subheader("Lead Scoring Weights")
w_whitepaper = st.sidebar.slider("+ Whitepaper Download", 0, 30, 10)
w_webinar = st.sidebar.slider("+ Webinar Attended", 0, 30, 15)
w_pricing3 = st.sidebar.slider("+ Pricing Page ≥3 visits", 0, 40, 20)
w_email3 = st.sidebar.slider("+ Email Opens ≥3", 0, 20, 5)
w_title = st.sidebar.slider("+ Title: Manager/Director/VP", 0, 30, 10)
w_size = st.sidebar.slider("+ Company Size ≥200", 0, 30, 15)
w_unsub = st.sidebar.slider("- Unsubscribed", -40, 0, -20)

def compute_score(row):
    return (
        w_whitepaper*row["downloaded_whitepaper"] +
        w_webinar*row["attended_webinar"] +
        w_pricing3*(row["visits_pricing_page"]>=3) +
        w_email3*(row["email_opens"]>=3) +
        w_title*(row["job_title"] in ["Manager","Director","VP"]) +
        w_size*(row["company_size"]>=200) +
        w_unsub*row["unsubscribed"]
    )

df["lead_score"] = df.apply(compute_score, axis=1)

mql_threshold = st.sidebar.slider("MQL Threshold", 0, 120, 60)
sql_threshold = st.sidebar.slider("SQL Threshold", 0, 120, 75)

def stage_from_score(row):
    if row["lead_score"] >= sql_threshold:
        return "SQL"
    if row["lead_score"] >= mql_threshold:
        return "MQL"
    return "Lead"

df["score_stage"] = df.apply(stage_from_score, axis=1)

# ---------------- Top KPIs ----------------
col1, col2, col3, col4 = st.columns(4)
with col1:
    st.metric("Leads", len(df))
with col2:
    st.metric("MQLs (by score)", int((df["score_stage"]=="MQL").sum()))
with col3:
    st.metric("SQLs (by score)", int((df["score_stage"]=="SQL").sum()))
with col4:
    st.metric("MRR (Simulated $)", int(df["mrr"].sum()))

# ---------------- Funnel Chart ----------------
st.subheader("Funnel: Lead → MQL → SQL → Customer")
funnel_counts = {
    "Lead": int((df["score_stage"]=="Lead").sum()),
    "MQL": int((df["score_stage"]=="MQL").sum()),
    "SQL": int((df["score_stage"]=="SQL").sum()),
    "Customer": int(df["converted_to_customer"].sum())
}
fig1, ax1 = plt.subplots()
ax1.bar(list(funnel_counts.keys()), list(funnel_counts.values()))
ax1.set_xlabel("Stage")
ax1.set_ylabel("Count")
st.pyplot(fig1)

# ---------------- Source Performance ----------------
st.subheader("Performance by Source")
source_perf = df.groupby("source").agg(
    leads=("lead_id","count"),
    mqls=("score_stage", lambda s: (s=="MQL").sum()),
    sqls=("score_stage", lambda s: (s=="SQL").sum()),
    customers=("converted_to_customer", "sum"),
    mrr=("mrr","sum")
).reset_index()

st.dataframe(source_perf)

fig2, ax2 = plt.subplots()
ax2.bar(source_perf["source"], source_perf["customers"])
ax2.set_xlabel("Source")
ax2.set_ylabel("Customers")
plt.xticks(rotation=20)
st.pyplot(fig2)

# ---------------- Lead Scoring Simulator ----------------
st.subheader("Lead Scoring Simulator")
example = {
    "downloaded_whitepaper": st.checkbox("Downloaded Whitepaper", value=True),
    "attended_webinar": st.checkbox("Attended Webinar", value=False),
    "visits_pricing_page": st.number_input("Pricing Page Visits", value=2, min_value=0, step=1),
    "email_opens": st.number_input("Email Opens", value=2, min_value=0, step=1),
    "job_title": st.selectbox("Job Title", ["Analyst","Manager","Director","VP","Founder"], index=1),
    "company_size": st.selectbox("Company Size", [10,25,50,100,200,500,1000], index=4),
    "unsubscribed": 1 if st.checkbox("Unsubscribed") else 0
}
example_score = (
    w_whitepaper*int(example["downloaded_whitepaper"]) +
    w_webinar*int(example["attended_webinar"]) +
    w_pricing3*int(example["visits_pricing_page"]>=3) +
    w_email3*int(example["email_opens"]>=3) +
    w_title*int(example["job_title"] in ["Manager","Director","VP"]) +
    w_size*int(example["company_size"]>=200) +
    w_unsub*int(example["unsubscribed"]==1)
)
st.write(f"**Simulated Lead Score:** {int(example_score)}")
stage = "SQL" if example_score>=sql_threshold else "MQL" if example_score>=mql_threshold else "Lead"
st.write(f"**Stage (by threshold):** {stage}")

# ---------------- Email Workflow Viewer ----------------
st.subheader("Automation Workflows (Reference)")
tab1, tab2, tab3 = st.tabs(["New Lead Nurture", "Free Trial Onboarding", "Churn Prevention"])

with tab1:
    st.markdown("""
1. Thank-you email + resource (Immediate)  
2. Case study (Day 2)  
3. Webinar invite (Day 5)  
4. If engaged → MQL + notify SDR
""")

with tab2:
    st.markdown("""
1. Welcome + setup guide (Day 0)  
2. Top 3 features (Day 2)  
3. Integrations video (Day 5)  
4. 1:1 onboarding call (Day 7)  
5. Upgrade offer (Day 14)
""")

with tab3:
    st.markdown("""
1. Detect churn (no logins 14d)  
2. Re-engagement email  
3. Offer extra trial days or discount  
""")

# ---------------- Leads Table & Export ----------------
st.subheader("Leads (Scored)")
st.dataframe(df.head(100))

csv = df.to_csv(index=False).encode("utf-8")
st.download_button("⬇️ Download Scored Leads CSV", csv, "scored_leads.csv", "text/csv")
