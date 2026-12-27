import streamlit as st
import pandas as pd
from supabase import create_client

st.set_page_config(page_title="ERRAND PAW", page_icon="🐾", layout="wide")


@st.cache_resource
def get_supabase_client():
    return create_client(st.secrets["SUPABASE_URL"], st.secrets["SUPABASE_KEY"])


supabase = get_supabase_client()


def load_campaigns():
    response = (
        supabase.table("errand_paw_campaigns")
        .select("*")
        .order("id", desc=True)
        .execute()
    )
    return pd.DataFrame(
        response.data or [],
        columns=["id", "title", "shelter", "target", "raised", "created_at"]
    )


def load_donations():
    response = (
        supabase.table("errand_paw_donations")
        .select("*")
        .order("id", desc=True)
        .execute()
    )
    rows = response.data or []

    if not rows:
        return pd.DataFrame(
            columns=["id", "campaign", "donor", "amount", "date"]
        )

    campaign_ids = list({
        row["campaign_id"] for row in rows
        if row.get("campaign_id") is not None
    })

    names = {}

    if campaign_ids:
        campaign_response = (
            supabase.table("errand_paw_campaigns")
            .select("id,title")
            .in_("id", campaign_ids)
            .execute()
        )
        names = {
            row["id"]: row["title"]
            for row in (campaign_response.data or [])
        }

    return pd.DataFrame([
        {
            "id": row.get("id"),
            "campaign": names.get(
                row.get("campaign_id"),
                "Campaign unavailable"
            ),
            "donor": row.get("donor"),
            "amount": row.get("amount"),
            "date": row.get("date")
        }
        for row in rows
    ])


# --------------------------------------------------
# ERRAND PAW MAIN DASHBOARD
# --------------------------------------------------

st.title("🐾 ERRAND PAW")
st.subheader("AI-Powered Fundraising Intelligence for Animal Welfare")

st.write(
    "Connecting animal shelters, rescuers and donors "
    "through digital fundraising and AI intelligence."
)

try:
    campaigns = load_campaigns()
except Exception as e:
    st.error(f"Could not load fundraising campaigns from Supabase: {e}")
    st.stop()

total_campaigns = len(campaigns)
total_raised = campaigns["raised"].fillna(0).sum() if total_campaigns else 0
total_target = campaigns["target"].fillna(0).sum() if total_campaigns else 0

a, b, c = st.columns(3)

a.metric("Campaigns", total_campaigns)
b.metric("Funds Raised", f"${total_raised:,.2f}")
c.metric("Fundraising Target", f"${total_target:,.2f}")

st.divider()



# --------------------------------------------------
# SHELTER MANAGEMENT
# --------------------------------------------------

st.divider()
st.header("🏠 Shelter Management")

st.subheader("Register a Shelter or Rescue Organisation")

with st.form("shelter_registration_form"):

    shelter_name = st.text_input("Shelter / Organisation Name")

    contact_person = st.text_input("Contact Person")

    shelter_email = st.text_input("Email Address")

    shelter_phone = st.text_input("Phone Number")

    s1, s2 = st.columns(2)

    with s1:
        shelter_state = st.text_input("State")

        shelter_city = st.text_input("City / LGA")

    with s2:
        animal_capacity = st.number_input(
            "Animal Capacity",
            min_value=0,
            value=0,
            step=1
        )

        animal_types = st.text_input(
            "Animal Types",
            placeholder="Dogs, Cats, Birds"
        )

    shelter_address = st.text_area("Full Address")

    shelter_description = st.text_area(
        "Organisation Description"
    )

    register_shelter = st.form_submit_button(
        "Register Shelter"
    )

if register_shelter:

    if shelter_name.strip():

        try:

            supabase.table("errand_paw_shelters").insert({
                "name": shelter_name.strip(),
                "contact_person": contact_person.strip(),
                "email": shelter_email.strip(),
                "phone": shelter_phone.strip(),
                "state": shelter_state.strip(),
                "city": shelter_city.strip(),
                "address": shelter_address.strip(),
                "animal_capacity": int(animal_capacity),
                "animal_types": animal_types.strip(),
                "description": shelter_description.strip()
            }).execute()

            st.success("Shelter registered successfully.")
            st.rerun()

        except Exception as e:

            st.error(f"Shelter registration failed: {e}")

    else:

        st.error("Please enter the shelter name.")


# Shelter Directory

st.subheader("Registered Shelters")

try:

    shelter_directory_response = (
        supabase.table("errand_paw_shelters")
        .select("*")
        .order("id", desc=True)
        .execute()
    )

    shelter_records = shelter_directory_response.data or []

    if shelter_records:

        shelter_directory = pd.DataFrame(shelter_records)

        st.metric(
            "Registered Shelters",
            len(shelter_records)
        )

        st.dataframe(
            shelter_directory[
                [
                    "id",
                    "name",
                    "contact_person",
                    "phone",
                    "email",
                    "state",
                    "city",
                    "animal_capacity",
                    "animal_types"
                ]
            ],
            hide_index=True,
            use_container_width=True
        )

    else:

        st.info("No shelters have been registered yet.")

except Exception as e:

    st.error(f"Could not load shelter directory: {e}")
    shelter_records = []

st.divider()
# --------------------------------------------------
# CAMPAIGN CREATION
# --------------------------------------------------

st.header("Create a Fundraising Campaign")

if not shelter_records:

    st.info(
        "Register a shelter before creating a new fundraising campaign."
    )

else:

    shelter_options = {
        f"{shelter['name']} — {shelter.get('city') or 'Location not supplied'} "
        f"(ID: {shelter['id']})": shelter
        for shelter in shelter_records
    }

    with st.form("campaign_form"):

        title = st.text_input("Campaign title")

        selected_shelter = st.selectbox(
            "Select Registered Shelter",
            list(shelter_options.keys())
        )

        target = st.number_input(
            "Fundraising target (USD)",
            min_value=1.0,
            value=100.0
        )

        create_campaign = st.form_submit_button(
            "Create Campaign"
        )

    if create_campaign:

        if title.strip():

            selected_shelter_record = shelter_options[
                selected_shelter
            ]

            try:

                supabase.table("errand_paw_campaigns").insert({
                    "title": title.strip(),
                    "shelter": selected_shelter_record["name"],
                    "shelter_id": int(selected_shelter_record["id"]),
                    "target": float(target),
                    "raised": 0
                }).execute()

                st.success("Campaign created successfully.")
                st.rerun()

            except Exception as e:

                st.error(f"Campaign could not be created: {e}")

        else:

            st.error("Please enter a campaign title.")

st.divider()

# --------------------------------------------------
# DONATION RECORDING
# --------------------------------------------------

st.header("Record a Donation")

if campaigns.empty:

    st.info("Create a campaign before recording donations.")

else:

    campaign_options = {
        f"{row['title']} — {row['shelter']} (ID: {row['id']})": int(row["id"])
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

            try:

                # Record donation and update campaign total atomically
                supabase.rpc(
                    "errand_paw_record_donation",
                    {
                        "p_campaign_id": int(campaign_id),
                        "p_donor": donor.strip(),
                        "p_amount": float(amount)
                    }
                ).execute()

                st.success("Donation recorded successfully.")
                st.rerun()

            except Exception as e:

                st.error(
                    "Donation could not be recorded. "
                    "The database transaction should have rolled back "
                    "if an operation failed. Check Donation History "
                    f"before retrying. Details: {e}"
                )

        else:
            st.error("Please enter the donor name.")

st.divider()
# --------------------------------------------------
# CAMPAIGN PROGRESS
# --------------------------------------------------

st.header("Fundraising Campaigns")

try:
    campaigns = load_campaigns()

except Exception as e:
    st.error(f"Could not refresh fundraising campaigns: {e}")
    campaigns = pd.DataFrame()

if campaigns.empty:

    st.info("No campaigns have been created yet.")

else:

    for _, campaign in campaigns.iterrows():

        st.subheader(campaign["title"])

        st.write(f"Shelter / Rescuer: {campaign['shelter']}")

        target = float(campaign["target"])
        raised = float(campaign["raised"] or 0)

        progress = min(raised / target, 1.0) if target > 0 else 0

        st.progress(progress)

        st.write(
            f"${raised:,.2f} raised of ${target:,.2f} "
            f"({progress * 100:.1f}%)"
        )

st.divider()
# --------------------------------------------------
# CAMPAIGN PERFORMANCE ANALYTICS
# --------------------------------------------------

st.divider()
st.header("📊 Campaign Performance Analytics")

try:

    analytics_campaigns = load_campaigns()

    analytics_donation_response = (
        supabase.table("errand_paw_donations")
        .select("campaign_id,amount")
        .execute()
    )

    analytics_donation_rows = analytics_donation_response.data or []

    if analytics_campaigns.empty:

        st.info(
            "Create fundraising campaigns to start generating "
            "campaign performance analytics."
        )

    else:

        analytics = analytics_campaigns.copy()

        analytics["target"] = pd.to_numeric(
            analytics["target"], errors="coerce"
        ).fillna(0)

        analytics["raised"] = pd.to_numeric(
            analytics["raised"], errors="coerce"
        ).fillna(0)

        if analytics_donation_rows:

            donation_data = pd.DataFrame(analytics_donation_rows)

            donation_data["amount"] = pd.to_numeric(
                donation_data["amount"], errors="coerce"
            ).fillna(0)

            donation_data["campaign_id_key"] = (
                donation_data["campaign_id"].astype(str)
            )

            donation_summary = (
                donation_data.groupby("campaign_id_key")
                .agg(
                    donation_count=("amount", "count"),
                    donation_total=("amount", "sum")
                )
                .reset_index()
            )

        else:

            donation_summary = pd.DataFrame(
                columns=[
                    "campaign_id_key",
                    "donation_count",
                    "donation_total"
                ]
            )

        analytics["campaign_id_key"] = analytics["id"].astype(str)

        analytics = analytics.merge(
            donation_summary,
            on="campaign_id_key",
            how="left"
        )

        analytics["donation_count"] = (
            analytics["donation_count"].fillna(0).astype(int)
        )

        analytics["donation_total"] = (
            analytics["donation_total"].fillna(0)
        )

        analytics["remaining"] = (
            analytics["target"] - analytics["raised"]
        ).clip(lower=0)

        analytics["achievement"] = (
            analytics["raised"] /
            analytics["target"].replace(0, float("nan"))
        ).fillna(0) * 100

        analytics["average_donation"] = (
            analytics["donation_total"] /
            analytics["donation_count"].replace(0, float("nan"))
        ).fillna(0)

        analytics["status"] = analytics["achievement"].apply(
            lambda value: "Completed" if value >= 100 else "In Progress"
        )

        # Overall fundraising metrics

        total_analytics_raised = analytics["raised"].sum()
        total_analytics_target = analytics["target"].sum()
        total_donations = analytics["donation_count"].sum()

        overall_achievement = (
            total_analytics_raised / total_analytics_target * 100
            if total_analytics_target > 0 else 0
        )

        average_donation = (
            total_analytics_raised / total_donations
            if total_donations > 0 else 0
        )

        completed_campaigns = (
            analytics["achievement"] >= 100
        ).sum()

        st.subheader("Overall Fundraising Performance")

        m1, m2, m3, m4 = st.columns(4)

        m1.metric(
            "Total Raised",
            f"${total_analytics_raised:,.2f}"
        )

        m2.metric(
            "Overall Target Achievement",
            f"{overall_achievement:.1f}%"
        )

        m3.metric(
            "Total Donations",
            f"{total_donations:,}"
        )

        m4.metric(
            "Completed Campaigns",
            int(completed_campaigns)
        )

        st.metric(
            "Average Donation",
            f"${average_donation:,.2f}"
        )

        st.divider()

        # Individual campaign performance

        st.subheader("Individual Campaign Performance")

        display_columns = [
            "title",
            "shelter",
            "target",
            "raised",
            "remaining",
            "achievement",
            "donation_count",
            "average_donation",
            "status"
        ]

        performance_table = analytics[display_columns].copy()

        performance_table = performance_table.rename(columns={
            "title": "Campaign",
            "shelter": "Shelter / Rescuer",
            "target": "Target ($)",
            "raised": "Raised ($)",
            "remaining": "Remaining ($)",
            "achievement": "Target Achieved (%)",
            "donation_count": "Donations",
            "average_donation": "Average Donation ($)",
            "status": "Status"
        })

        st.dataframe(
            performance_table,
            hide_index=True,
            use_container_width=True
        )

        st.divider()

        # Campaign comparison

        st.subheader("Campaign Comparison")

        ranked_campaigns = analytics.sort_values(
            by="raised",
            ascending=False
        )

        chart_data = ranked_campaigns[
            ["title", "raised"]
        ].set_index("title")

        st.write("Campaigns ranked by funds raised")

        st.bar_chart(chart_data)

        st.divider()

        # Downloadable report

        st.subheader("Download Performance Report")

        report = performance_table.to_csv(index=False).encode("utf-8")

        st.download_button(
            label="Download Campaign Analytics (CSV)",
            data=report,
            file_name="errand_paw_campaign_analytics.csv",
            mime="text/csv"
        )

except Exception as e:

    st.error(
        f"Campaign analytics could not be generated: {e}"
    )
# --------------------------------------------------
# DONOR INTELLIGENCE
# --------------------------------------------------

st.divider()
st.header("🤝 Donor Intelligence")

try:

    donor_response = (
        supabase.table("errand_paw_donations")
        .select("donor,amount,date")
        .execute()
    )

    donor_rows = donor_response.data or []

    if not donor_rows:

        st.info(
            "Donor intelligence will appear after donations "
            "have been recorded."
        )

    else:

        donor_data = pd.DataFrame(donor_rows)

        donor_data["donor"] = (
            donor_data["donor"]
            .fillna("")
            .astype(str)
            .str.strip()
        )

        donor_data["amount"] = pd.to_numeric(
            donor_data["amount"],
            errors="coerce"
        ).fillna(0)

        donor_data = donor_data[
            donor_data["donor"] != ""
        ].copy()

        if donor_data.empty:

            st.info(
                "No named donors are available for analysis."
            )

        else:

            # Standardize donor names for grouping.
            # This prevents differences in capitalization
            # from counting the same name as separate donors.

            donor_data["donor_key"] = (
                donor_data["donor"].str.lower()
            )

            donor_summary = (
                donor_data.groupby("donor_key")
                .agg(
                    donor=("donor", "first"),
                    donations=("amount", "count"),
                    total_contributed=("amount", "sum"),
                    average_donation=("amount", "mean"),
                    last_donation=("date", "max")
                )
                .reset_index(drop=True)
            )

            donor_summary = donor_summary.sort_values(
                "total_contributed",
                ascending=False
            )

            unique_donors = len(donor_summary)

            total_donor_contributions = (
                donor_summary["total_contributed"].sum()
            )

            total_donor_transactions = (
                donor_summary["donations"].sum()
            )

            repeat_donors = (
                donor_summary["donations"] > 1
            ).sum()

            average_per_donor = (
                total_donor_contributions / unique_donors
                if unique_donors > 0 else 0
            )

            # Overall donor metrics

            st.subheader("Donor Overview")

            d1, d2, d3, d4 = st.columns(4)

            d1.metric(
                "Unique Donors",
                f"{unique_donors:,}"
            )

            d2.metric(
                "Total Contributions",
                f"${total_donor_contributions:,.2f}"
            )

            d3.metric(
                "Repeat Donors",
                f"{repeat_donors:,}"
            )

            d4.metric(
                "Average per Donor",
                f"${average_per_donor:,.2f}"
            )

            st.caption(
                f"Recorded donation transactions: "
                f"{total_donor_transactions:,}"
            )

            st.divider()

            # Top donors

            st.subheader("Top Donors")

            top_donors = donor_summary.head(10).copy()

            top_donor_chart = (
                top_donors[
                    ["donor", "total_contributed"]
                ]
                .set_index("donor")
            )

            st.bar_chart(top_donor_chart)

            st.divider()

            # Repeat donor analysis

            st.subheader("Repeat Donor Analysis")

            repeat_donor_table = donor_summary[
                donor_summary["donations"] > 1
            ].copy()

            if repeat_donor_table.empty:

                st.info(
                    "No repeat donors have been identified yet."
                )

            else:

                st.write(
                    "Donors with more than one recorded contribution:"
                )

                st.dataframe(
                    repeat_donor_table[
                        [
                            "donor",
                            "donations",
                            "total_contributed",
                            "average_donation"
                        ]
                    ].rename(columns={
                        "donor": "Donor",
                        "donations": "Number of Donations",
                        "total_contributed": "Total Contributed ($)",
                        "average_donation": "Average Donation ($)"
                    }),
                    hide_index=True,
                    use_container_width=True
                )

            st.divider()

            # Complete donor ranking

            st.subheader("Donor Contribution Rankings")

            donor_report = donor_summary.rename(columns={
                "donor": "Donor",
                "donations": "Number of Donations",
                "total_contributed": "Total Contributed ($)",
                "average_donation": "Average Donation ($)",
                "last_donation": "Last Donation"
            })

            st.dataframe(
                donor_report.drop(
                    columns=["donor_key"],
                    errors="ignore"
                ),
                hide_index=True,
                use_container_width=True
            )

            # Download donor report

            st.subheader("Download Donor Report")

            donor_csv = donor_report.to_csv(
                index=False
            ).encode("utf-8")

            st.download_button(
                label="Download Donor Intelligence Report (CSV)",
                data=donor_csv,
                file_name="errand_paw_donor_intelligence.csv",
                mime="text/csv"
            )

except Exception as e:

    st.error(
        f"Donor intelligence could not be generated: {e}"
    )
    # --------------------------------------------------
# FUNDRAISING REPORTS
# --------------------------------------------------

st.divider()
st.header("📑 Fundraising Reports")

try:

    report_campaigns = load_campaigns()

    report_response = (
        supabase.table("errand_paw_donations")
        .select("id,campaign_id,donor,amount,date")
        .order("id", desc=True)
        .execute()
    )

    report_rows = report_response.data or []

    report_donations = pd.DataFrame(report_rows)

    # Campaign report

    st.subheader("Campaign Summary Report")

    if report_campaigns.empty:

        st.info("No campaigns are available for reporting.")

        campaign_report = pd.DataFrame()

    else:

        campaign_report = report_campaigns.copy()

        campaign_report["target"] = pd.to_numeric(
            campaign_report["target"],
            errors="coerce"
        ).fillna(0)

        campaign_report["raised"] = pd.to_numeric(
            campaign_report["raised"],
            errors="coerce"
        ).fillna(0)

        campaign_report["remaining"] = (
            campaign_report["target"] - campaign_report["raised"]
        ).clip(lower=0)

        campaign_report["achievement_percent"] = (
            campaign_report["raised"] /
            campaign_report["target"].replace(0, float("nan"))
        ).fillna(0) * 100

        campaign_report = campaign_report.rename(columns={
            "title": "Campaign",
            "shelter": "Shelter / Rescuer",
            "target": "Target ($)",
            "raised": "Raised ($)",
            "remaining": "Remaining ($)",
            "achievement_percent": "Target Achieved (%)"
        })

        campaign_columns = [
            "Campaign",
            "Shelter / Rescuer",
            "Target ($)",
            "Raised ($)",
            "Remaining ($)",
            "Target Achieved (%)"
        ]

        st.dataframe(
            campaign_report[campaign_columns],
            hide_index=True,
            use_container_width=True
        )

        st.download_button(
            "Download Campaign Summary (CSV)",
            data=campaign_report[campaign_columns].to_csv(
                index=False
            ).encode("utf-8"),
            file_name="errand_paw_campaign_report.csv",
            mime="text/csv"
        )

    st.divider()

    # Donation transaction report

    st.subheader("Donation Transaction Report")

    if report_donations.empty:

        st.info("No donation transactions are available for reporting.")

    else:

        report_donations["amount"] = pd.to_numeric(
            report_donations["amount"],
            errors="coerce"
        ).fillna(0)

        report_donations["donor"] = (
            report_donations["donor"]
            .fillna("")
            .astype(str)
            .str.strip()
        )

        # Attach campaign names

        report_campaign_names = {}

        if not report_campaigns.empty:

            report_campaign_names = {
                str(row["id"]): row["title"]
                for _, row in report_campaigns.iterrows()
            }

        report_donations["Campaign"] = (
            report_donations["campaign_id"]
            .astype(str)
            .map(report_campaign_names)
            .fillna("Campaign unavailable")
        )

        report_donations["Report Date"] = pd.to_datetime(
            report_donations["date"],
            errors="coerce",
            utc=True
        ).dt.date

        # Date range filter

        valid_dates = report_donations["Report Date"].dropna()

        if not valid_dates.empty:

            earliest_date = min(valid_dates)
            latest_date = max(valid_dates)

            selected_dates = st.date_input(
                "Filter report by donation date",
                value=(earliest_date, latest_date),
                min_value=earliest_date,
                max_value=latest_date,
                key="fundraising_report_date_range"
            )

            if len(selected_dates) == 2:

                start_date, end_date = selected_dates

                filtered_donations = report_donations[
                    report_donations["Report Date"].between(
                        start_date,
                        end_date
                    )
                ].copy()

            else:

                filtered_donations = report_donations.copy()

        else:

            st.info(
                "Donation dates are unavailable. "
                "The report will include all recorded transactions."
            )

            filtered_donations = report_donations.copy()

        # Transaction summary

        filtered_total = filtered_donations["amount"].sum()

        filtered_count = len(filtered_donations)

        filtered_average = (
            filtered_total / filtered_count
            if filtered_count > 0 else 0
        )

        r1, r2, r3 = st.columns(3)

        r1.metric(
            "Transactions",
            f"{filtered_count:,}"
        )

        r2.metric(
            "Total Donations",
            f"${filtered_total:,.2f}"
        )

        r3.metric(
            "Average Donation",
            f"${filtered_average:,.2f}"
        )

        transaction_columns = [
            "id",
            "Report Date",
            "Campaign",
            "donor",
            "amount"
        ]

        transaction_report = filtered_donations[
            transaction_columns
        ].rename(columns={
            "id": "Donation ID",
            "donor": "Donor",
            "amount": "Amount ($)"
        })

        st.dataframe(
            transaction_report,
            hide_index=True,
            use_container_width=True
        )

        st.download_button(
            "Download Donation Transactions (CSV)",
            data=transaction_report.to_csv(
                index=False
            ).encode("utf-8"),
            file_name="errand_paw_donation_transactions.csv",
            mime="text/csv"
        )

        st.divider()

        # Donor contribution report

        st.subheader("Donor Contribution Report")

        donor_report_data = filtered_donations[
            filtered_donations["donor"] != ""
        ].copy()

        if donor_report_data.empty:

            st.info("No named donors are available in this report.")

        else:

            donor_report_data["donor_key"] = (
                donor_report_data["donor"].str.lower()
            )

            donor_report = (
                donor_report_data.groupby("donor_key")
                .agg(
                    Donor=("donor", "first"),
                    Donations=("amount", "count"),
                    Total_Contributed=("amount", "sum")
                )
                .reset_index(drop=True)
                .sort_values(
                    "Total_Contributed",
                    ascending=False
                )
            )

            donor_report = donor_report.rename(columns={
                "Total_Contributed": "Total Contributed ($)"
            })

            st.dataframe(
                donor_report,
                hide_index=True,
                use_container_width=True
            )

            st.download_button(
                "Download Donor Contributions (CSV)",
                data=donor_report.to_csv(
                    index=False
                ).encode("utf-8"),
                file_name="errand_paw_donor_report.csv",
                mime="text/csv"
            )

except Exception as e:

    st.error(
        f"Fundraising reports could not be generated: {e}"
    )
# --------------------------------------------------
# DONATION HISTORY
# --------------------------------------------------

st.header("Donation History")

try:

    donations = load_donations()

    if donations.empty:
        st.info("No donations recorded yet.")

    else:
        st.dataframe(donations, use_container_width=True)

except Exception as e:
    st.error(f"Could not load donation history: {e}")

st.caption("ERRAND PAW | Building Solutions for Animal Welfare")

# --------------------------------------------------
# ADOPTION SPEED PREDICTION
# Separate CatBoost model; does not modify model.py
# --------------------------------------------------

st.divider()
st.header("🐾 Adoption Prediction")

st.write(
    "Estimate the likely PetFinder adoption-speed category "
    "from a pet profile. This is an experimental model, "
    "not a guarantee of adoption timing."
)

with st.expander("Enter pet profile", expanded=False):

    st.caption(
        "Use the numeric PetFinder dataset codes for Type, Breed, "
        "Gender, Color, State and other coded fields."
    )

    with st.form("adoption_prediction_form"):

        p1, p2, p3 = st.columns(3)

        with p1:

            pet_type = st.selectbox(
                "Type (1=Dog, 2=Cat)",
                [1, 2],
                index=0
            )

            age = st.number_input(
                "Age (months)",
                min_value=0,
                max_value=500,
                value=12
            )

            breed1 = st.number_input(
                "Breed1 code",
                min_value=0,
                value=0,
                step=1
            )

            breed2 = st.number_input(
                "Breed2 code (0 if none)",
                min_value=0,
                value=0,
                step=1
            )

            gender = st.selectbox(
                "Gender code (1=Male, 2=Female)",
                [1, 2],
                index=0
            )

            color1 = st.number_input(
                "Color1 code",
                min_value=0,
                value=0,
                step=1
            )

            color2 = st.number_input(
                "Color2 code",
                min_value=0,
                value=0,
                step=1
            )

            color3 = st.number_input(
                "Color3 code",
                min_value=0,
                value=0,
                step=1
            )

        with p2:

            maturity = st.selectbox(
                "MaturitySize code (1–4)",
                [1, 2, 3, 4],
                index=1
            )

            fur = st.selectbox(
                "FurLength code (1–3)",
                [1, 2, 3],
                index=1
            )

            vaccinated = st.selectbox(
                "Vaccinated code (1=Yes, 2=No, 3=Not sure)",
                [1, 2, 3],
                index=2
            )

            dewormed = st.selectbox(
                "Dewormed code (1=Yes, 2=No, 3=Not sure)",
                [1, 2, 3],
                index=2
            )

            sterilized = st.selectbox(
                "Sterilized code (1=Yes, 2=No, 3=Not sure)",
                [1, 2, 3],
                index=2
            )

            health = st.selectbox(
                "Health code (1=Healthy, 2=Minor injury, 3=Serious injury)",
                [1, 2, 3],
                index=0
            )

            quantity = st.number_input(
                "Quantity of pets",
                min_value=1,
                value=1,
                step=1
            )

            fee = st.number_input(
                "Adoption fee",
                min_value=0,
                value=0,
                step=1
            )

            care_cost = st.number_input(
                "Estimated daily care cost (USD)",
                min_value=0.0,
                value=5.0,
                step=0.5
            )

            support_days = st.number_input(
                "Planned fundraising support period (days)",
                min_value=1,
                value=30,
                step=1
            )

        with p3:

            state = st.number_input(
                "PetFinder State code",
                min_value=0,
                value=0,
                step=1
            )

            rescuer_id = st.text_input(
                "RescuerID (exact ID if known)",
                value=""
            )

            video_amt = st.number_input(
                "VideoAmt",
                min_value=0,
                value=0,
                step=1
            )

            photo_amt = st.number_input(
                "PhotoAmt",
                min_value=0,
                value=1,
                step=1
            )

            pet_name = st.text_input(
                "Pet name (optional)",
                value=""
            )

        description = st.text_area(
            "Pet description (optional)",
            height=100
        )

        predict_adoption = st.form_submit_button(
            "Predict adoption speed"
        )

    if predict_adoption:

        try:

            from adoption_inference import AdoptionPredictor

            predictor = AdoptionPredictor()

            # Model diagnostics
            with st.expander("Model diagnostics"):

                st.write("Loaded model:", predictor.model_path)
                st.write("Model size (MB):", predictor.model_size_mb)
                st.write("Number of trees:", predictor.model_tree_count)

            pet_profile = {
                "Type": pet_type,
                "Name": pet_name,
                "Age": age,
                "Breed1": breed1,
                "Breed2": breed2,
                "Gender": gender,
                "Color1": color1,
                "Color2": color2,
                "Color3": color3,
                "MaturitySize": maturity,
                "FurLength": fur,
                "Vaccinated": vaccinated,
                "Dewormed": dewormed,
                "Sterilized": sterilized,
                "Health": health,
                "Quantity": quantity,
                "Fee": fee,
                "State": state,
                "RescuerID": rescuer_id,
                "VideoAmt": video_amt,
                "Description": description,
                "PhotoAmt": photo_amt
            }

            result = predictor.predict(pet_profile)

            st.subheader("Prediction result")

            st.metric(
                "Predicted adoption-speed class",
                result["predicted_class"]
            )

            st.write(result["class_meaning"])

            st.metric(
                "Model confidence",
                f'{result["confidence"]:.1%}'
            )

            st.write("Class probabilities")

            probability_table = pd.DataFrame([
                {
                    "Class": k,
                    "Meaning": {
                        0: "Same day",
                        1: "Within 1 week",
                        2: "Within 1 month",
                        3: "Within 3 months",
                        4: "Not within first 3 months"
                    }[k],
                    "Probability": v
                }
                for k, v in result["probabilities"].items()
            ])

            st.dataframe(
                probability_table,
                hide_index=True,
                use_container_width=True
            )

            st.caption(
                "Independent test benchmark: accuracy 43.85%, "
                "macro-F1 0.3887, quadratic weighted kappa 0.3982. "
                "These are benchmark results, not a guarantee "
                "of individual prediction accuracy."
            )

            # --------------------------------------------------
            # FUNDRAISING SUPPORT PLANNER
            # --------------------------------------------------

            st.divider()
            st.subheader("💝 Fundraising Support Planner")

            predicted_class = int(result["predicted_class"])

            if predicted_class >= 4:
                fundraising_priority = "High"
            elif predicted_class >= 2:
                fundraising_priority = "Moderate"
            else:
                fundraising_priority = "Standard"

            fundraising_target = care_cost * support_days

            st.metric(
                "Suggested Fundraising Target",
                f"${fundraising_target:,.2f}"
            )

            st.metric(
                "Adoption Support Priority",
                fundraising_priority
            )

            st.write(
                f"Planned support period: {support_days} days"
            )

            st.write(
                f"Estimated daily care cost: ${care_cost:,.2f}"
            )

            st.caption(
                "The support priority is a simple planning indicator "
                "based on the predicted adoption-speed category. "
                "The fundraising target is calculated independently "
                "from the daily care cost and support period entered. "
                "Neither predicts actual donations or guarantees adoption."
            )

        except Exception as e:

            st.error(f"Prediction could not run: {e}")

            st.info(
                "Check that the model files are in the models/ folder, "
                "that adoption_inference.py and train_adoption_model.py "
                "are in the repository root, and CatBoost is installed."
            )
            

