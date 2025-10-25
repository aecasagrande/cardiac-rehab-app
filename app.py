import streamlit as st
import pandas as pd
from datetime import datetime, timedelta

# --- Configuration ---
st.set_page_config(layout="wide", page_title="Cardiac Rehab Tracker")
DATA_FILE = "patient_tracker.csv"
WEEKS_DUE = 6


# --- Helper Functions ---

def load_data():
    """Loads patient data from the CSV file."""
    try:
        df = pd.read_csv(DATA_FILE, parse_dates=["LastTelemetryDate"])
    except FileNotFoundError:
        # If no file exists, create an empty one
        df = pd.DataFrame(columns=["LastName", "FirstName", "LastTelemetryDate"])
        df.to_csv(DATA_FILE, index=False)

    # Ensure date column is proper datetime, handling blanks
    df["LastTelemetryDate"] = pd.to_datetime(df["LastTelemetryDate"], errors='coerce')
    return df


def save_data(df):
    """Saves the dataframe back to the CSV file."""
    # Sort by name before saving
    df = df.sort_values(by=["LastName", "FirstName"]).reset_index(drop=True)
    df.to_csv(DATA_FILE, index=False)


def get_full_name(row):
    """Combines LastName and FirstName."""
    return f"{row['LastName']}, {row['FirstName']}"


# --- Main Application ---
st.title("❤️ Cardiac Rehab Telemetry Tracker")

# Load the main patient data
patient_df = load_data()

# --- Sidebar: Patient Management ---
st.sidebar.header("Manage Patients")

# Section: Initial Import
st.sidebar.subheader("1. Initial Patient Import")
st.sidebar.info(
    "Only use this to add patients from your *existing* list. Names must be in 'LastName' and 'FirstName' columns.")
uploaded_file = st.sidebar.file_uploader("Upload your patient .csv", type=["csv"])

if uploaded_file:
    try:
        import_df = pd.read_csv(uploaded_file)

        # Check for required columns
        if "LastName" not in import_df.columns or "FirstName" not in import_df.columns:
            st.sidebar.error("Error: CSV must have columns named 'LastName' and 'FirstName'.")
        else:
            new_patients_count = 0
            current_names = set(patient_df.apply(get_full_name, axis=1))

            new_records = []
            for _, row in import_df.iterrows():
                full_name = f"{row['LastName']}, {row['FirstName']}"
                if full_name not in current_names:
                    new_records.append({
                        "LastName": row["LastName"],
                        "FirstName": row["FirstName"],
                        "LastTelemetryDate": pd.NaT  # NaT = Not a Time (blank date)
                    })
                    new_patients_count += 1

            if new_patients_count > 0:
                new_df = pd.DataFrame(new_records)
                patient_df = pd.concat([patient_df, new_df], ignore_index=True)
                save_data(patient_df)
                st.sidebar.success(f"Successfully added {new_patients_count} new patients!")
                st.rerun()  # Refresh the app to show new data
            else:
                st.sidebar.warning("No new patients found in the file.")

    except Exception as e:
        st.sidebar.error(f"An error occurred: {e}")

# Section: Add a Single Patient
st.sidebar.subheader("2. Add a Single Patient")
with st.sidebar.form("new_patient_form", clear_on_submit=True):
    new_last = st.text_input("Last Name")
    new_first = st.text_input("First Name")
    submit_new = st.form_submit_button("Add Patient")

    if submit_new and new_last and new_first:
        new_record = pd.DataFrame([{
            "LastName": new_last,
            "FirstName": new_first,
            "LastTelemetryDate": pd.NaT
        }])
        patient_df = pd.concat([patient_df, new_record], ignore_index=True)
        save_data(patient_df)
        st.sidebar.success(f"Added: {new_last}, {new_first}")
        st.rerun()

# Section: Update Patient Assessment
st.sidebar.subheader("3. Update Assessment Date")
if not patient_df.empty:
    patient_df["FullName"] = patient_df.apply(get_full_name, axis=1)
    patient_list = [""] + sorted(patient_df["FullName"].tolist())

    selected_patient_name = st.sidebar.selectbox("Select patient to update:", patient_list)

    if selected_patient_name:
        assessment_date = st.sidebar.date_input("Date of new assessment:", datetime.today())

        if st.sidebar.button("Update Assessment"):
            # Find the patient and update their date
            patient_df.loc[patient_df["FullName"] == selected_patient_name, "LastTelemetryDate"] = pd.to_datetime(
                assessment_date)
            save_data(patient_df)
            st.sidebar.success(f"Updated {selected_patient_name}!")
            st.rerun()
else:
    st.sidebar.info("Add patients to begin.")

# --- Main Page: Due List ---
st.header("Telemetry Due List")
st.markdown(
    "This list shows patients who have not had a telemetry assessment in the last 6 weeks, or who have never had one.")

if patient_df.empty:
    st.info("No patients in the system. Please add patients using the sidebar.")
else:
    # 1. Get the class date
    class_date = st.date_input("Select Class Date:", datetime.today())

    # 2. Calculate the "due" threshold
    # Anyone assessed *before* this date is due.
    due_threshold_date = class_date - timedelta(weeks=WEEKS_DUE)

    # 3. Find due patients
    # Condition 1: Their last assessment was before the threshold date
    is_overdue = patient_df["LastTelemetryDate"] < due_threshold_date
    # Condition 2: They have no assessment date (NaT)
    is_new = patient_df["LastTelemetryDate"].isna()

    due_patients_df = patient_df[is_overdue | is_new].copy()

    # 4. Sort alphabetically
    due_patients_df = due_patients_df.sort_values(by=["LastName", "FirstName"])

    st.subheader(f"Patients Due for Assessment (Week of {class_date.strftime('%B %d, %Y')})")

    # 5. Display in columns for printing
    if due_patients_df.empty:
        st.success("✅ No patients are due for telemetry this week.")
    else:
        due_list = due_patients_df.apply(get_full_name, axis=1).tolist()

        st.info(
            f"**{len(due_list)} patients are due.** Use your browser's print function (Ctrl+P or Cmd+P) to print this list.")

        # Set up 3 columns
        num_columns = 3
        cols = st.columns(num_columns)

        # Distribute names across the columns
        for i, name in enumerate(due_list):
            col_index = i % num_columns
            cols[col_index].write(name)

# --- Optional: View All Patients ---
with st.expander("View All Patients and Assessment Dates"):
    if not patient_df.empty:
        # Format the date for display, handling blanks
        display_df = patient_df.copy()
        display_df["LastTelemetryDate"] = display_df["LastTelemetryDate"].dt.strftime('%Y-%m-%d').fillna("---")
        st.dataframe(display_df[["LastName", "FirstName", "LastTelemetryDate"]], use_container_width=True)
    else:
        st.write("No patients in the system.")