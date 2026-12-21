import streamlit as st
import pandas as pd
import sqlite3

st.set_page_config(
    page_title="ERRAND PAW",
    page_icon="🐾",
    layout="wide"
)

DB = "errand_paw.db"


def get_connection():
    return sqlite3.connect(DB)


def init_db():
    with get_connection() as conn:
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


init_db()

st.title("🐾 ERRAND PAW")
st.subheader("AI-Powered Fundraising Intelligence for Animal Welfare")

st.write(
    "Connecting animal shelters, rescuers and donors "
    "through digital fundraising and AI intelligence."
)

# Load campaigns
with get_connection() as conn:
    campaigns = pd.read_sql_query(
        "SELECT * FROM campaigns ORDER BY id DESC", conn
    )

total_campaigns = len(campaigns)
total_raised = campaigns["raised"].sum() if total_campaigns else 0
total_target = campaigns["target"].sum() if total_campaigns else 0

a, b, c = st.columns(3)
a.metric("Campaigns", total_campaigns)
b.metric("Funds Raised", f"${total_raised:,.2f}")
c.metric("Fundraising Target", f"${total_target:,.2f}")

st.divider()

# Campaign creation
st.header("Create a Fundraising Campaign")

with st.form("campaign_form"):
    title = st.text_input("Campaign title")
    shelter = st.text_input("Shelter or rescuer name")
    target = st.number_input(
        "Fundraising target (USD)",
        min_value=1.0,
        value=100.0
    )

    create_campaign = st.form_submit_button("Create Campaign")

if create_campaign:
    if title.strip() and shelter.strip():
        with get_connection() as conn:
            conn.execute(
                """
                INSERT INTO campaigns (title, shelter, target)
                VALUES (?, ?, ?)
                """,
                (title.strip(), shelter.strip(), target)
            )

        st.success("Campaign created successfully.")
        st.rerun()
    else:
        st.error("Please complete all campaign fields.")

st.divider()

# Donation recording
st.header("Record a Donation")

if campaigns.empty:
    st.info("Create a campaign before recording donations.")
else:
    campaign_options = {
        f"{row['title']} — {row['shelter']} (ID: {row['id']})":
        int(row["id"])
        for _, row in campaigns.iterrows()
    }

    with st.form("donation_form"):
        selected_campaign = st.selectbox(
            "Select campaign",
            list(campaign_options.keys())
        )

        donor = st.text_input("Donor name")
        amount = st.number_input(
            "Donation amount (USD)",
            min_value=1.0,
            value=10.0
        )

        record_donation = st.form_submit_button("Record Donation")

    if record_donation:
        if donor.strip():
            campaign_id = campaign_options[selected_campaign]

            with get_connection() as conn:
                conn.execute(
                    """
                    INSERT INTO donations
                    (campaign_id, donor, amount)
                    VALUES (?, ?, ?)
                    """,
                    (campaign_id, donor.strip(), amount)
                )

                conn.execute(
                    """
                    UPDATE campaigns
                    SET raised = raised + ?
                    WHERE id = ?
                    """,
                    (amount, campaign_id)
                )

            st.success("Donation recorded successfully.")
            st.rerun()
        else:
            st.error("Please enter the donor name.")

st.divider()

# Campaign progress
st.header("Fundraising Campaigns")

with get_connection() as conn:
    campaigns = pd.read_sql_query(
        "SELECT * FROM campaigns ORDER BY id DESC", conn
    )

if campaigns.empty:
    st.info("No campaigns have been created yet.")
else:
    for _, campaign in campaigns.iterrows():
        st.subheader(campaign["title"])
        st.write(f"Shelter / Rescuer: {campaign['shelter']}")

        target = float(campaign["target"])
        raised = float(campaign["raised"])
        progress = min(raised / target, 1.0) if target > 0 else 0

        st.progress(progress)
        st.write(
            f"${raised:,.2f} raised of ${target:,.2f} "
            f"({progress * 100:.1f}%)"
        )

st.divider()

# Donation history
st.header("Donation History")

with get_connection() as conn:
    donations = pd.read_sql_query(
        """
        SELECT
            donations.id,
            campaigns.title AS campaign,
            donations.donor,
            donations.amount,
            donations.date
        FROM donations
        LEFT JOIN campaigns
        ON donations.campaign_id = campaigns.id
        ORDER BY donations.id DESC
        """,
        conn
    )

if donations.empty:
    st.info("No donations recorded yet.")
else:
    st.dataframe(donations, use_container_width=True)

st.caption("ERRAND PAW | Building Solutions for Animal Welfare")
