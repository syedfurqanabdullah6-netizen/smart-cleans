
import streamlit as st
import pandas as pd

# Page settings
st.set_page_config(
    page_title="SMARTCLEAN",
    page_icon="🧹",
    layout="wide"
)

# Initialize session state
if "files" not in st.session_state:
    st.session_state.files = []

# Website title
st.title("🧹 SMARTCLEAN")
st.subheader("AI-Powered Digital Clutter Cleaner")

st.write(
    "Welcome! Organize your digital files "
    "and identify unnecessary files easily."
)

# Sidebar
st.sidebar.title("SMARTCLEAN MENU")

page = st.sidebar.radio(
    "Select Page",
    ["Home", "Upload Files", "File Analysis", "Reports"]
)

files = st.session_state.files

# Calculate statistics
total_files = len(files)
total_size = sum(f["size"] for f in files)
duplicate_count = sum(
    1 for f in files
    if f["name"].lower() in [
        x["name"].lower() for x in files[:files.index(f)]
    ]
)
storage_mb = total_size / (1024 * 1024)

# Home page
if page == "Home":

    st.header("📊 Dashboard")

    col1, col2, col3 = st.columns(3)

    col1.metric("Total Files", total_files)
    col2.metric("Duplicate Files", duplicate_count)
    col3.metric("Storage Used", f"{storage_mb:.2f} MB")

    st.info("Welcome to your SMARTCLEAN dashboard!")

# Upload page
elif page == "Upload Files":

    st.header("📁 Upload Your Files")

    uploaded_files = st.file_uploader(
        "Choose your files",
        type=["pdf", "docx", "txt", "jpg", "jpeg", "png"],
        accept_multiple_files=True
    )

    if st.button("Analyze Uploaded Files"):
        if uploaded_files:
            st.session_state.files = [
                {
                    "name": file.name,
                    "size": file.size,
                    "type": file.type or "Unknown"
                }
                for file in uploaded_files
            ]
            st.success("Files analyzed and added successfully!")
        else:
            st.warning("Please upload files first.")

# File Analysis page
elif page == "File Analysis":

    st.header("🔍 File Analysis")

    if files:
        df = pd.DataFrame(files)

        df["Size (KB)"] = (
            df["size"] / 1024
        ).round(2)

        st.dataframe(
            df[["name", "type", "Size (KB)"]],
            use_container_width=True
        )

        st.subheader("Duplicate File Names")

        duplicates = df[
            df["name"].duplicated(keep=False)
        ]

        if not duplicates.empty:
            st.warning("Duplicate file names found!")
            st.dataframe(duplicates)
        else:
            st.success("No duplicate file names found.")

        st.subheader("File Type Summary")

        st.bar_chart(df["type"].value_counts())

    else:
        st.info("Please upload files to see the analysis.")

# Reports page
elif page == "Reports":

    st.header("📈 Storage Reports")

    if files:
        report = pd.DataFrame(files)

        report["Size (KB)"] = (
            report["size"] / 1024
        ).round(2)

        st.metric("Total Files", total_files)
        st.metric("Total Storage", f"{storage_mb:.2f} MB")

        st.bar_chart(
            report.groupby("type")["size"].sum()
        )

        st.download_button(
            "Download CSV Report",
            data=report.to_csv(index=False),
            file_name="smartclean_report.csv",
            mime="text/csv"
        )

    else:
        st.info("Upload files to generate your report.")
