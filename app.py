
import streamlit as st
import pandas as pd
import numpy as np
import joblib
import plotly.express as px
import os
import hmac

# ============================================================
# PAGE CONFIGURATION
# ============================================================

st.set_page_config(
    page_title="Employee Attrition Management System",
    page_icon="💼",
    layout="wide",
    initial_sidebar_state="expanded"
)

# ============================================================
# MODEL AND FEATURE CONFIGURATION
# ============================================================

MODEL_PATH = "employee_model.pkl"

FEATURE_COLUMNS = [
    "age",
    "gender",
    "years_at_company",
    "job_role",
    "monthly_income",
    "work-life_balance",
    "job_satisfaction",
    "performance_rating",
    "number_of_promotions",
    "overtime",
    "distance_from_home",
    "education_level",
    "marital_status",
    "number_of_dependents",
    "job_level",
    "company_size",
    "company_tenure_(in_months)",
    "remote_work",
    "leadership_opportunities",
    "innovation_opportunities",
    "company_reputation",
    "employee_recognition"
]

# ============================================================
# CUSTOM CSS
# ============================================================

st.markdown("""
<style>

#MainMenu {visibility:hidden;}
footer {visibility:hidden;}

.block-container {
    padding-top: 1.5rem;
    padding-bottom: 2rem;
}

[data-testid="stMetric"] {
    background: #172554;
    padding: 18px;
    border-radius: 12px;
    border: 1px solid #334155;
}

[data-testid="stMetricLabel"] {
    color: #CBD5E1;
}

[data-testid="stMetricValue"] {
    color: white;
    font-weight: bold;
}

.dashboard-header {
    background: linear-gradient(120deg,#0F172A,#1D4ED8);
    padding: 28px;
    border-radius: 15px;
    color: white;
    margin-bottom: 20px;
}

.login-container {
    max-width: 500px;
    margin: auto;
    padding: 25px;
    background: #172554;
    border-radius: 15px;
}

.small-text {
    color: #94A3B8;
}

</style>
""", unsafe_allow_html=True)

# ============================================================
# ADMIN AUTHENTICATION
# ============================================================

ADMIN_USERNAME = "admin"
ADMIN_PASSWORD = "Kranti@12345"

if "authenticated" not in st.session_state:
    st.session_state.authenticated = False

if "employee_data" not in st.session_state:
    st.session_state.employee_data = None


def login():

    st.markdown(
        """
        <div class="dashboard-header">
            <h1>💼 Employee Attrition System</h1>
            <p>Administrator Login Portal</p>
        </div>
        """,
        unsafe_allow_html=True
    )

    st.markdown("### 🔐 Admin Authentication")

    with st.form("admin_login"):

        username = st.text_input(
            "Admin Username",
            placeholder="Enter username"
        )

        password = st.text_input(
            "Admin Password",
            type="password",
            placeholder="Enter password"
        )

        submitted = st.form_submit_button(
            "Login to Dashboard",
            use_container_width=True
        )

        if submitted:

            if not ADMIN_USERNAME or not ADMIN_PASSWORD:
                st.error(
                    "Admin credentials are not configured. "
                    "Set ADMIN_USERNAME and ADMIN_PASSWORD in Streamlit secrets."
                )

            elif (
                hmac.compare_digest(username, ADMIN_USERNAME)
                and hmac.compare_digest(password, ADMIN_PASSWORD)
            ):

                st.session_state.authenticated = True
                st.rerun()

            else:
                st.error("Invalid username or password.")

    st.caption("Authorized HR administrators only.")


# ============================================================
# STOP APPLICATION IF NOT AUTHENTICATED
# ============================================================

if not st.session_state.authenticated:

    login()
    st.stop()


# ============================================================
# LOAD MACHINE LEARNING MODEL
# ============================================================

@st.cache_resource
def load_model():

    if not os.path.exists(MODEL_PATH):
        raise FileNotFoundError(
            "employee_model.pkl not found. "
            "Place it in the same folder as app.py."
        )

    return joblib.load(MODEL_PATH)


try:
    model = load_model()

except Exception as e:
    st.error(f"Model loading failed: {e}")
    st.stop()


# Use the feature order recorded by the trained model when available.
model_features = getattr(model, "feature_names_in_", None)

if model_features is not None:
    MODEL_FEATURES = list(model_features)

    if set(MODEL_FEATURES) != set(FEATURE_COLUMNS):
        st.error(
            "The model feature names do not match this application's "
            "22 configured features. Update FEATURE_COLUMNS to match "
            "your training dataset."
        )
        st.stop()

else:
    MODEL_FEATURES = FEATURE_COLUMNS


# ============================================================
# PREDICTION FUNCTIONS
# ============================================================

def predict_employees(df):

    missing = [
        col for col in MODEL_FEATURES
        if col not in df.columns
    ]

    if missing:
        raise ValueError(
            "Missing required columns: " + ", ".join(missing)
        )

    # Extra columns such as employee_id are not sent to the model.
    X = df[MODEL_FEATURES].copy()

    predictions = model.predict(X)

    # Identify the class representing attrition.
    classes = list(getattr(model, "classes_", [0, 1]))

    if 1 not in classes:
        raise ValueError(
            "Model must use class 1 for employee attrition (Leave)."
        )

    results = df.copy()

    results["Prediction"] = [
        "Left" if value == 1 else "Stayed"
        for value in predictions
    ]

    if hasattr(model, "predict_proba"):

        probabilities = model.predict_proba(X)

        leave_index = classes.index(1)

        results["Leave Probability (%)"] = (
            probabilities[:, leave_index] * 100
        ).round(2)

        results["Risk Level"] = results[
            "Leave Probability (%)"
        ].apply(
            lambda x:
            "High Risk" if x >= 70
            else "Medium Risk" if x >= 40
            else "Low Risk"
        )

    else:

        results["Leave Probability (%)"] = np.nan
        results["Risk Level"] = "Unavailable"

    return results


# ============================================================
# SIDEBAR
# ============================================================

with st.sidebar:

    st.title("HR Admin Panel")

    st.markdown("---")

    st.success("Administrator Logged In")

    st.write("### Navigation")

    page = st.radio(
        "Select Module",
        [
            "Dashboard",
            "Employee Predictions",
            "Single Employee Prediction",
            "Employee Records",
            "About System"
        ]
    )

    st.markdown("---")

    st.write("### Machine Learning Model")

    st.info("Logistic Regression")

    st.write("### Technologies")

    st.write("""
    - Python
    - Streamlit
    - Pandas
    - NumPy
    - Scikit-learn
    - Plotly
    """)

    st.markdown("---")

    if st.button("Logout", use_container_width=True):

        st.session_state.authenticated = False
        st.rerun()


# ============================================================
# HEADER
# ============================================================

st.markdown(
    """
    <div class="dashboard-header">
        <h1>Employee Attrition Management System</h1>
        <p>HR Analytics | Employee Retention | Machine Learning</p>
    </div>
    """,
    unsafe_allow_html=True
)


# ============================================================
# DASHBOARD PAGE
# ============================================================

if page == "Dashboard":

    st.subheader("HR Analytics Dashboard")

    st.write(
        "Upload your employee dataset to generate predictions "
        "and analyze employee attrition."
    )

    uploaded_file = st.file_uploader(
        "Upload Employee Dataset (CSV)",
        type=["csv"],
        key="dashboard_upload"
    )

    if uploaded_file is not None:

        try:

            raw_df = pd.read_csv(uploaded_file)

            with st.spinner("Analyzing employee data..."):

                results = predict_employees(raw_df)

                st.session_state.employee_data = results

            st.success("Employee analysis completed successfully!")

        except Exception as e:

            st.error(f"Unable to process dataset: {e}")

    df = st.session_state.employee_data

    if df is None:

        st.info(
            "Please upload your employee CSV dataset to view "
            "the complete HR dashboard."
        )

    else:

        total = len(df)

        left = (df["Prediction"] == "Left").sum()

        stayed = (df["Prediction"] == "Stayed").sum()

        attrition_rate = (
            (left / total) * 100 if total else 0
        )

        high_risk = (
            (df["Risk Level"] == "High Risk").sum()
            if "Risk Level" in df.columns else 0
        )

        # ---------------- KPI CARDS ----------------

        st.markdown("### Key Performance Indicators")

        c1, c2, c3, c4 = st.columns(4)

        c1.metric(
            "Total Employees",
            f"{total:,}"
        )

        c2.metric(
            "Predicted to Leave",
            f"{left:,}"
        )

        c3.metric(
            "Predicted to Stay",
            f"{stayed:,}"
        )

        c4.metric(
            "Predicted Attrition Rate",
            f"{attrition_rate:.2f}%"
        )

        st.write("")

        c5, c6 = st.columns(2)

        c5.metric("High Risk Employees", high_risk)

        c6.metric(
            "Employee Retention Rate",
            f"{(stayed / total * 100) if total else 0:.2f}%"
        )

        st.markdown("---")

        # ---------------- CHARTS ----------------

        st.markdown("### Employee Attrition Analytics")

        col1, col2 = st.columns(2)

        with col1:

            status_df = pd.DataFrame({
                "Employee Status": ["Predicted to Stay", "Predicted to Leave"],
                "Employees": [stayed, left]
            })

            fig = px.pie(
                status_df,
                names="Employee Status",
                values="Employees",
                hole=0.55,
                title="Employee Attrition Distribution"
            )

            st.plotly_chart(
                fig,
                use_container_width=True
            )

        with col2:

            if "Risk Level" in df.columns:

                risk_df = (
                    df["Risk Level"]
                    .value_counts()
                    .rename_axis("Risk Level")
                    .reset_index(name="Employees")
                )

                fig = px.bar(
                    risk_df,
                    x="Risk Level",
                    y="Employees",
                    color="Risk Level",
                    title="Employee Risk Distribution",
                    text="Employees"
                )

                st.plotly_chart(
                    fig,
                    use_container_width=True
                )

        # ---------------- JOB ROLE ANALYSIS ----------------

        st.markdown("### Attrition by Job Role")

        if "job_role" in df.columns:

            role_df = (
                df[df["Prediction"] == "Left"]
                .groupby("job_role")
                .size()
                .reset_index(name="Employees Predicted to Leave")
            )

            if not role_df.empty:

                fig = px.bar(
                    role_df,
                    x="job_role",
                    y="Employees Predicted to Leave",
                    title="Predicted Attrition by Job Role",
                    text="Employees Predicted to Leave"
                )

                st.plotly_chart(
                    fig,
                    use_container_width=True
                )

            else:
                st.info("No predicted departures found.")

        # ---------------- SATISFACTION ANALYSIS ----------------

        st.markdown("### Job Satisfaction Analysis")

        if "job_satisfaction" in df.columns:

            satisfaction_df = (
                df.groupby(
                    ["job_satisfaction", "Prediction"]
                )
                .size()
                .reset_index(name="Employees")
            )

            fig = px.bar(
                satisfaction_df,
                x="job_satisfaction",
                y="Employees",
                color="Prediction",
                barmode="group",
                title="Job Satisfaction vs Predicted Attrition"
            )

            st.plotly_chart(
                fig,
                use_container_width=True
            )

        # ---------------- HIGH RISK TABLE ----------------

        st.markdown("---")

        st.markdown("### Employees Requiring Attention")

        if "Leave Probability (%)" in df.columns:

            risk_employees = df[
                df["Prediction"] == "Left"
            ].sort_values(
                "Leave Probability (%)",
                ascending=False
            )

            if not risk_employees.empty:

                display_cols = [
                    c for c in [
                        "age",
                        "job_role",
                        "monthly_income",
                        "job_satisfaction",
                        "work-life_balance",
                        "Leave Probability (%)",
                        "Risk Level"
                    ]
                    if c in risk_employees.columns
                ]

                st.dataframe(
                    risk_employees[display_cols],
                    use_container_width=True,
                    hide_index=True
                )

            else:

                st.success(
                    "No employees were predicted to leave."
                )

        st.caption(
            "Predictions are estimates from the trained model, "
            "not confirmed resignation decisions."
        )


# ============================================================
# EMPLOYEE PREDICTIONS PAGE
# ============================================================

elif page == "Employee Predictions":

    st.subheader("Batch Employee Attrition Prediction")

    uploaded_file = st.file_uploader(
        "Upload Employee CSV",
        type=["csv"],
        key="batch_upload"
    )

    if uploaded_file is not None:

        try:

            df = pd.read_csv(uploaded_file)

            st.write("### Uploaded Employee Dataset")

            st.dataframe(
                df.head(10),
                use_container_width=True
            )

            if st.button(
                "Run Attrition Prediction",
                use_container_width=True
            ):

                with st.spinner("Predicting employee attrition..."):

                    results = predict_employees(df)

                    st.session_state.employee_data = results

                st.success("Predictions completed!")

        except Exception as e:

            st.error(f"Prediction error: {e}")

    results = st.session_state.employee_data

    if results is not None:

        st.markdown("---")

        st.subheader("Prediction Results")

        filter_status = st.selectbox(
            "Filter Employee Status",
            ["All", "Left", "Stayed"]
        )

        if filter_status == "All":
            filtered_df = results

        else:
            filtered_df = results[
                results["Prediction"] == filter_status
            ]

        st.dataframe(
            filtered_df,
            use_container_width=True,
            hide_index=True
        )

        csv = results.to_csv(index=False).encode("utf-8")

        st.download_button(
            "Download Complete Prediction Report",
            data=csv,
            file_name="Employee_Attrition_Report.csv",
            mime="text/csv",
            use_container_width=True
        )


# ============================================================
# SINGLE EMPLOYEE PREDICTION
# ============================================================

elif page == "Single Employee Prediction":

    st.subheader("Individual Employee Analysis")

    st.write(
        "Enter employee details to estimate their attrition risk."
    )

    with st.form("employee_form"):

        left_col, right_col = st.columns(2)

        with left_col:

            age = st.number_input(
                "Age", 18, 70, 30
            )

            gender = st.selectbox(
                "Gender", ["Male", "Female"]
            )

            years_at_company = st.number_input(
                "Years at Company", 0, 40, 5
            )

            job_role = st.selectbox(
                "Job Role",
                ["Education", "Finance", "Healthcare",
                 "Media", "Technology"]
            )

            monthly_income = st.number_input(
                "Monthly Income (₹)",
                1000, 100000, 25000
            )

            work_life_balance = st.selectbox(
                "Work Life Balance",
                ["Poor", "Fair", "Good", "Excellent"]
            )

            job_satisfaction = st.selectbox(
                "Job Satisfaction",
                ["Low", "Medium", "High", "Very High"]
            )

            performance_rating = st.selectbox(
                "Performance Rating",
                ["Below Average", "Low", "Average", "High"]
            )

            number_of_promotions = st.number_input(
                "Number of Promotions", 0, 15, 1
            )

            overtime = st.selectbox(
                "Overtime", ["No", "Yes"]
            )

            distance_from_home = st.number_input(
                "Distance From Home", 1, 100, 10
            )

        with right_col:

            education_level = st.selectbox(
                "Education Level",
                ["High School", "Associate Degree",
                 "Bachelor's Degree", "Master's Degree", "PhD"]
            )

            marital_status = st.selectbox(
                "Marital Status",
                ["Single", "Married", "Divorced"]
            )

            number_of_dependents = st.number_input(
                "Number of Dependents", 0, 10, 1
            )

            job_level = st.selectbox(
                "Job Level", ["Entry", "Mid", "Senior"]
            )

            company_size = st.selectbox(
                "Company Size", ["Small", "Medium", "Large"]
            )

            company_tenure = st.number_input(
                "Company Tenure (Months)", 1, 500, 60
            )

            remote_work = st.selectbox(
                "Remote Work", ["No", "Yes"]
            )

            leadership = st.selectbox(
                "Leadership Opportunities", ["No", "Yes"]
            )

            innovation = st.selectbox(
                "Innovation Opportunities", ["No", "Yes"]
            )

            company_reputation = st.selectbox(
                "Company Reputation",
                ["Poor", "Fair", "Good", "Excellent"]
            )

            employee_recognition = st.selectbox(
                "Employee Recognition",
                ["Low", "Medium", "High", "Very High"]
            )

        submitted = st.form_submit_button(
            "Predict Employee Attrition",
            use_container_width=True
        )

    if submitted:

        input_data = pd.DataFrame([{

            "age": age,
            "gender": gender,
            "years_at_company": years_at_company,
            "job_role": job_role,
            "monthly_income": monthly_income,
            "work-life_balance": work_life_balance,
            "job_satisfaction": job_satisfaction,
            "performance_rating": performance_rating,
            "number_of_promotions": number_of_promotions,
            "overtime": overtime,
            "distance_from_home": distance_from_home,
            "education_level": education_level,
            "marital_status": marital_status,
            "number_of_dependents": number_of_dependents,
            "job_level": job_level,
            "company_size": company_size,
            "company_tenure_(in_months)": company_tenure,
            "remote_work": remote_work,
            "leadership_opportunities": leadership,
            "innovation_opportunities": innovation,
            "company_reputation": company_reputation,
            "employee_recognition": employee_recognition

        }])

        try:

            result = predict_employees(input_data)

            prediction = result["Prediction"].iloc[0]

            st.markdown("---")

            st.subheader("Prediction Result")

            col1, col2 = st.columns(2)

            with col1:

                if prediction == "Left":

                    st.error(
                        "Employee is predicted to LEAVE"
                    )

                else:

                    st.success(
                        "Employee is predicted to STAY"
                    )

            with col2:

                if pd.notna(
                    result["Leave Probability (%)"].iloc[0]
                ):

                    probability = result[
                        "Leave Probability (%)"
                    ].iloc[0]

                    st.metric(
                        "Leave Probability",
                        f"{probability:.2f}%"
                    )

                    st.progress(
                        int(round(probability))
                    )

                else:

                    st.info(
                        "Probability is unavailable for this model."
                    )

            st.write("### Employee Details")

            st.dataframe(
                input_data,
                use_container_width=True
            )

            csv = result.to_csv(index=False).encode("utf-8")

            st.download_button(
                "Download Employee Prediction",
                data=csv,
                file_name="Single_Employee_Prediction.csv",
                mime="text/csv"
            )

        except Exception as e:

            st.error(f"Prediction failed: {e}")


# ============================================================
# EMPLOYEE RECORDS PAGE
# ============================================================

elif page == "Employee Records":

    st.subheader("Employee Records Management")

    df = st.session_state.employee_data

    if df is None:

        st.warning(
            "Upload an employee CSV from the Dashboard first."
        )

    else:

        search = st.text_input(
            "Search by Job Role"
        )

        filtered = df.copy()

        if search:

            if "job_role" in filtered.columns:

                filtered = filtered[
                    filtered["job_role"].astype(str)
                    .str.contains(search, case=False, na=False)
                ]

            else:

                st.warning("Job role column is unavailable.")

        if "Prediction" in filtered.columns:

            status = st.selectbox(
                "Employee Status",
                ["All", "Left", "Stayed"]
            )

            if status != "All":

                filtered = filtered[
                    filtered["Prediction"] == status
                ]

        st.write(
            f"Displaying {len(filtered)} employee records."
        )

        st.dataframe(
            filtered,
            use_container_width=True,
            hide_index=True
        )

        csv = filtered.to_csv(index=False).encode("utf-8")

        st.download_button(
            "Download Employee Records",
            data=csv,
            file_name="Employee_Records.csv",
            mime="text/csv"
        )


# ============================================================
# ABOUT PAGE
# ============================================================

elif page == "About System":

    st.subheader("About Employee Attrition Management System")

    st.write("""
    The Employee Attrition Management System is a Machine Learning
    based application developed to analyze employee information
    and predict whether an employee is likely to stay or leave
    an organization.

    The application helps HR administrators understand employee
    attrition patterns and identify employees who may require
    additional attention.

    **Machine Learning Algorithm:**
    Logistic Regression

    **Technologies Used:**
    - Python
    - Streamlit
    - Pandas
    - NumPy
    - Scikit-learn
    - Plotly
    - Joblib

    **Main Modules:**
    1. Admin Authentication
    2. HR Analytics Dashboard
    3. Individual Employee Prediction
    4. Batch Employee Prediction
    5. Employee Records Management
    6. Prediction Report Download
    """)

    st.info(
        "This application provides decision-support estimates. "
        "Predictions should not be used as the sole basis for "
        "employment decisions."
    )


# ============================================================
# FOOTER
# ============================================================

st.markdown("---")

st.markdown(
    """
    <div style="text-align:center;color:gray;padding:10px;">
        
    </div>
    """,
    unsafe_allow_html=True
)
