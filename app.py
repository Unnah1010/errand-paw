
import streamlit as st
import pandas as pd
import sqlite3

st.set_page_config(
    page_title="ERRAND PAW",
    page_icon="🐾",
    layout="wide"
)

DB = "errand_paw.db"

def init_db():
    conn = sqlite3.connect(DB)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS campaigns (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            shelter TEXT NOT NULL,
            target REAL NOT NULL,
            raised REAL DEFAULT 0
        )
    """)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS donations (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            campaign_id INTEGER,
            donor TEXT,
            amount REAL,
            date TEXT DEFAULT CURRENT_TIMESTAMP
        )
    """)
    conn.commit()
    conn.close()

init_db()

st.title("🐾 ERRAND PAW")
st.subheader("AI-Powered Fundraising Intelligence for Animal Welfare")

st.write(
    "Empowering animal shelters and rescuers "
    "through data science, AI and digital fundraising."
)

conn = sqlite3.connect(DB)
campaigns = pd.read_sql_query(
    "SELECT * FROM campaigns", conn
)

total_campaigns = len(campaigns)
total_raised = campaigns["raised"].sum() if total_campaigns else 0
total_target = campaigns["target"].sum() if total_campaigns else 0

a, b, c = st.columns(3)

a.metric("Campaigns", total_campaigns)
b.metric("Funds Raised", f"${total_raised:,.2f}")
c.metric("Fundraising Target", f"${total_target:,.2f}")

st.divider()

st.header("Fundraising Campaigns")

if campaigns.empty:
    st.info("No campaigns created yet. Create your first campaign below.")
else:
    st.dataframe(campaigns, use_container_width=True)

st.divider()

st.header("Create a Campaign")

with st.form("campaign_form"):
    title = st.text_input("Campaign title")
    shelter = st.text_input("Shelter or rescuer name")
    target = st.number_input(
        "Fundraising target (USD)",
        min_value=1.0,
        value=100.0
    )

    submitted = st.form_submit_button("Create Campaign")

    if submitted:
        if title.strip() and shelter.strip():
            conn.execute(
                "INSERT INTO campaigns (title, shelter, target) VALUES (?, ?, ?)",
                (title.strip(), shelter.strip(), target)
            )
            conn.commit()
            st.success("Campaign created successfully!")
            st.rerun()
        else:
            st.error("Please complete all fields.")

conn.close()

st.caption("ERRAND PAW | Building Solutions for Animal Welfare")
                 
