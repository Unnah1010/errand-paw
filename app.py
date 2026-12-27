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
# CAMPAIGN CREATION
# --------------------------------------------------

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

        try:
            supabase.table("errand_paw_campaigns").insert({
                "title": title.strip(),
                "shelter": shelter.strip(),
                "target": float(target),
                "raised": 0
            }).execute()

            st.success("Campaign created successfully.")
            st.rerun()

        except Exception as e:
            st.error(f"Campaign could not be created: {e}")

    else:
        st.error("Please complete all campaign fields.")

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

                # Insert donation
                supabase.table("errand_paw_donations").insert({
                    "campaign_id": campaign_id,
                    "donor": donor.strip(),
                    "amount": float(amount)
                }).execute()

                # Retrieve current campaign total
                current = (
                    supabase.table("errand_paw_campaigns")
                    .select("raised")
                    .eq("id", campaign_id)
                    .single()
                    .execute()
                )

                raised_now = float(current.data.get("raised") or 0)

                # Update campaign total
                supabase.table("errand_paw_campaigns").update({
                    "raised": raised_now + float(amount)
                }).eq("id", campaign_id).execute()

                st.success("Donation recorded successfully.")
                st.rerun()

            except Exception as e:

                st.error(
                    "The donation operation did not finish successfully. "
                    "Check Donation History before trying again to avoid "
                    f"recording it twice. Details: {e}"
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

        except Exception as e:

            st.error(f"Prediction could not run: {e}")

            st.info(
                "Check that the model files are in the models/ folder, "
                "that adoption_inference.py and train_adoption_model.py "
                "are in the repository root, and CatBoost is installed."
            )
