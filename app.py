# -------------------------------------------------------------------
# AdoptionSpeed prediction (experimental CatBoost model; separate
# from the existing fundraising and legacy Logistic Regression code)
# -------------------------------------------------------------------
st.divider()
st.header("🐾 Adoption Prediction")
st.write(
    "Estimate the likely PetFinder adoption-speed category from a pet profile. "
    "This is an experimental model, not a guarantee of adoption timing."
)

with st.expander("Enter pet profile", expanded=False):
    st.caption(
        "Use the numeric PetFinder dataset codes for Type, Breed, Gender, "
        "Color, State and the other coded fields. Do not enter readable names "
        "unless you have converted them to the official PetFinder codes."
    )
    with st.form("adoption_prediction_form"):
        p1, p2, p3 = st.columns(3)
        with p1:
            pet_type = st.selectbox("Type (1=Dog, 2=Cat)", [1, 2], index=0)
            age = st.number_input("Age (months)", min_value=0, max_value=500, value=12)
            breed1 = st.number_input("Breed1 code", min_value=0, value=0, step=1)
            breed2 = st.number_input("Breed2 code (0 if none)", min_value=0, value=0, step=1)
            gender = st.selectbox("Gender code (1=Male, 2=Female)", [1, 2], index=0)
            color1 = st.number_input("Color1 code", min_value=0, value=0, step=1)
            color2 = st.number_input("Color2 code", min_value=0, value=0, step=1)
            color3 = st.number_input("Color3 code", min_value=0, value=0, step=1)
        with p2:
            maturity = st.selectbox("MaturitySize code (1–4)", [1, 2, 3, 4], index=1)
            fur = st.selectbox("FurLength code (1–3)", [1, 2, 3], index=1)
            vaccinated = st.selectbox("Vaccinated code (1=Yes, 2=No, 3=Not sure)", [1, 2, 3], index=2)
            dewormed = st.selectbox("Dewormed code (1=Yes, 2=No, 3=Not sure)", [1, 2, 3], index=2)
            sterilized = st.selectbox("Sterilized code (1=Yes, 2=No, 3=Not sure)", [1, 2, 3], index=2)
            health = st.selectbox("Health code (1=Healthy, 2=Minor injury, 3=Serious injury)", [1, 2, 3], index=0)
            quantity = st.number_input("Quantity of pets", min_value=1, value=1, step=1)
            fee = st.number_input("Adoption fee", min_value=0, value=0, step=1)
        with p3:
            state = st.number_input("PetFinder State code", min_value=0, value=0, step=1)
            rescuer_id = st.text_input("RescuerID (exact ID if known)", value="")
            video_amt = st.number_input("VideoAmt", min_value=0, value=0, step=1)
            photo_amt = st.number_input("PhotoAmt", min_value=0, value=1, step=1)
            pet_name = st.text_input("Pet name (optional)", value="")
        description = st.text_area("Pet description (optional)", height=100)
        predict_adoption = st.form_submit_button("Predict adoption speed")

    if predict_adoption:
        try:
            from adoption_inference import AdoptionPredictor
            predictor = AdoptionPredictor()

            with st.expander("Model diagnostics"):
                st.write("Loaded model:", predictor.model_path)
                st.write("Model size (MB):", predictor.model_size_mb)
                st.write("Number of trees:", predictor.model_tree_count)

            pet_profile = {
                "Type": pet_type, "Name": pet_name, "Age": age,
                "Breed1": breed1, "Breed2": breed2, "Gender": gender,
                "Color1": color1, "Color2": color2, "Color3": color3,
                "MaturitySize": maturity, "FurLength": fur,
                "Vaccinated": vaccinated, "Dewormed": dewormed,
                "Sterilized": sterilized, "Health": health,
                "Quantity": quantity, "Fee": fee, "State": state,
                "RescuerID": rescuer_id, "VideoAmt": video_amt,
                "Description": description, "PhotoAmt": photo_amt,
            }
            result = predictor.predict(pet_profile)
            st.subheader("Prediction result")
            st.metric("Predicted adoption-speed class", result["predicted_class"])
            st.write(result["class_meaning"])
            st.metric("Model confidence", f'{result["confidence"]:.1%}')
            st.write("Class probabilities")
            probability_table = pd.DataFrame(
                [{"Class": k, "Meaning": {
                    0: "Same day", 1: "Within 1 week",
                    2: "Within 1 month", 3: "Within 3 months",
                    4: "Not within first 3 months"
                }[k], "Probability": v} for k, v in result["probabilities"].items()]
            )
            st.dataframe(probability_table, hide_index=True, use_container_width=True)
            st.caption(
                "Experimental validation: accuracy 41.31%, macro-F1 0.3620, "
                "quadratic weighted kappa 0.3791. Predictions may be wrong."
            )
        except Exception as e:
            st.error(f"Prediction could not run: {e}")
            st.info(
                "Check that the model files are in the models/ folder and "
                "CatBoost is installed from requirements.txt."
            )
            
