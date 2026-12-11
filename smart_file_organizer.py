
import streamlit as st
import pandas as pd
import os
import shutil
import hashlib
from pathlib import Path
from datetime import datetime

# ---------------------------------------
# PAGE CONFIGURATION
# ---------------------------------------

st.set_page_config(
    page_title="SMARTCLEAN - AI File Organizer",
    page_icon="🧹",
    layout="wide"
)

st.title("🧹 SMARTCLEAN")
st.subheader("🤖 AI Smart File Organizer")

st.write(
    "Intelligently classify, preview and organize "
    "your digital files into suitable folders."
)

st.divider()

# ---------------------------------------
# FILE CATEGORIES
# ---------------------------------------

FILE_CATEGORIES = {
    "Images": [
        ".jpg", ".jpeg", ".png", ".gif", ".bmp",
        ".webp", ".svg", ".tiff", ".ico"
    ],
    "Documents": [
        ".pdf", ".doc", ".docx", ".txt", ".ppt",
        ".pptx", ".xls", ".xlsx", ".csv"
    ],
    "Videos": [
        ".mp4", ".mkv", ".avi", ".mov",
        ".wmv", ".flv", ".webm"
    ],
    "Audio": [
        ".mp3", ".wav", ".aac", ".flac",
        ".ogg", ".m4a"
    ],
    "Archives": [
        ".zip", ".rar", ".7z", ".tar", ".gz"
    ],
    "Programs": [
        ".exe", ".msi", ".py", ".java",
        ".cpp", ".c", ".js"
    ]
}

OUTPUT_FOLDER = "SMARTCLEAN_Organized"


# ---------------------------------------
# FILE CLASSIFICATION
# ---------------------------------------

def classify_file(file_path):

    extension = file_path.suffix.lower()

    for category, extensions in FILE_CATEGORIES.items():
        if extension in extensions:
            return category

    return "Others"


# ---------------------------------------
# DUPLICATE DETECTION
# ---------------------------------------

def calculate_hash(file_path):

    sha256 = hashlib.sha256()

    with open(file_path, "rb") as file:

        for chunk in iter(lambda: file.read(1024 * 1024), b""):
            sha256.update(chunk)

    return sha256.hexdigest()


# ---------------------------------------
# UNIQUE DESTINATION NAME
# ---------------------------------------

def get_unique_path(destination):

    if not destination.exists():
        return destination

    counter = 1

    while True:

        new_path = destination.with_name(
            f"{destination.stem}_{counter}{destination.suffix}"
        )

        if not new_path.exists():
            return new_path

        counter += 1


# ---------------------------------------
# SCAN FILES
# ---------------------------------------

def scan_files(folder, check_duplicates=True):

    root = Path(folder).expanduser().resolve()

    if not root.exists() or not root.is_dir():
        raise ValueError("Please enter a valid folder.")

    output = (root / OUTPUT_FOLDER).resolve()

    records = []
    hashes = {}
    errors = 0

    for current, directories, filenames in os.walk(
        root, followlinks=False
    ):

        current_path = Path(current)

        # Do not scan the organizer's output folder
        directories[:] = [
            directory for directory in directories
            if not (current_path / directory).is_symlink()
            and (current_path / directory).resolve() != output
        ]

        for filename in filenames:

            file_path = current_path / filename

            try:

                if file_path.is_symlink():
                    continue

                if not file_path.is_file():
                    continue

                category = classify_file(file_path)
                size = file_path.stat().st_size

                duplicate = False

                if check_duplicates:

                    file_hash = calculate_hash(file_path)

                    if file_hash in hashes:
                        duplicate = True
                        original = hashes[file_hash]
                    else:
                        hashes[file_hash] = str(file_path)
                        original = ""

                else:
                    file_hash = ""
                    original = ""

                records.append({
                    "File Name": filename,
                    "Original Path": str(file_path),
                    "Category": category,
                    "Size (MB)": round(size / (1024 ** 2), 2),
                    "Duplicate": duplicate,
                    "Duplicate Of": original,
                    "SHA256": file_hash
                })

            except (OSError, PermissionError):
                errors += 1

    return records, errors


# ---------------------------------------
# ORGANIZE FILES
# ---------------------------------------

def organize_files(records):

    moved = 0
    failed = 0
    activity = []

    for record in records:

        source = Path(record["Original Path"])

        try:

            if not source.is_file() or source.is_symlink():
                failed += 1
                continue

            root = Path(st.session_state.organizer_root)

            # Make sure the source belongs to the selected root
            if not source.resolve().is_relative_to(root.resolve()):
                failed += 1
                continue

            category = record["Category"]

            destination_folder = root / OUTPUT_FOLDER / category

            destination_folder.mkdir(
                parents=True,
                exist_ok=True
            )

            destination = get_unique_path(
                destination_folder / source.name
            )

            shutil.move(str(source), str(destination))

            moved += 1

            activity.append({
                "File": source.name,
                "Category": category,
                "New Location": str(destination),
                "Status": "Organized"
            })

        except (OSError, PermissionError, ValueError):
            failed += 1

    return moved, failed, activity


# ---------------------------------------
# SIDEBAR
# ---------------------------------------

st.sidebar.title("⚙️ Organizer Settings")

folder_path = st.sidebar.text_input(
    "Folder to organize",
    value=str(Path.home() / "Downloads")
)

check_duplicates = st.sidebar.checkbox(
    "Enable duplicate detection",
    value=True
)

st.sidebar.info(
    "Files are scanned first. Nothing is moved until "
    "you review and confirm the operation."
)

scan_button = st.sidebar.button(
    "🔍 Scan Files",
    type="primary",
    use_container_width=True
)


# ---------------------------------------
# SCANNING
# ---------------------------------------

if scan_button:

    st.session_state.pop("organizer_records", None)
    st.session_state.pop("organizer_activity", None)

    try:

        with st.spinner("Scanning and classifying files..."):

            records, errors = scan_files(
                folder_path,
                check_duplicates
            )

            st.session_state.organizer_records = records
            st.session_state.organizer_root = str(
                Path(folder_path).expanduser().resolve()
            )
            st.session_state.organizer_errors = errors

    except Exception as error:
        st.error(f"Scanning failed: {error}")


# ---------------------------------------
# DASHBOARD
# ---------------------------------------

if "organizer_records" in st.session_state:

    records = st.session_state.organizer_records
    df = pd.DataFrame(records)

    st.success("File scanning completed!")

    # SUMMARY
    st.header("📊 File Overview")

    col1, col2, col3, col4 = st.columns(4)

    col1.metric("Total Files", len(df))

    col2.metric(
        "Images",
        int((df["Category"] == "Images").sum())
        if not df.empty else 0
    )

    col3.metric(
        "Documents",
        int((df["Category"] == "Documents").sum())
        if not df.empty else 0
    )

    col4.metric(
        "Duplicates",
        int(df["Duplicate"].sum())
        if not df.empty else 0
    )

    st.caption(
        f"Files that could not be read: "
        f"{st.session_state.organizer_errors}"
    )

    # CATEGORY CHART
    st.divider()
    st.header("📁 Smart File Categories")

    if not df.empty:

        category_count = df["Category"].value_counts()

        c1, c2 = st.columns(2)

        with c1:
            st.subheader("Files by Category")
            st.bar_chart(category_count)

        with c2:
            st.subheader("Storage by Category")

            st.bar_chart(
                df.groupby("Category")["Size (MB)"]
                .sum()
                .sort_values(ascending=False)
            )

    # PREVIEW
    st.divider()
    st.header("👁️ Organization Preview")

    st.write(
        "Review where each file will be moved before organizing."
    )

    preview_category = st.selectbox(
        "Choose file category",
        ["All"] + sorted(df["Category"].unique().tolist())
        if not df.empty else ["All"]
    )

    preview_df = df.copy()

    if preview_category != "All":
        preview_df = preview_df[
            preview_df["Category"] == preview_category
        ]

    if not preview_df.empty:

        st.dataframe(
            preview_df[
                ["File Name", "Category", "Size (MB)", "Duplicate"]
            ],
            use_container_width=True,
            hide_index=True
        )

    # DUPLICATE REPORT
    st.divider()
    st.header("🔁 Duplicate File Detection")

    if not df.empty and "Duplicate" in df.columns:

        duplicates = df[df["Duplicate"] == True]

        if not duplicates.empty:

            st.warning(
                f"{len(duplicates)} duplicate file(s) detected."
            )

            st.dataframe(
                duplicates[
                    ["File Name", "Original Path", "Duplicate Of"]
                ],
                use_container_width=True,
                hide_index=True
            )

        else:
            st.success("No duplicate files found.")

    # ORGANIZATION CONFIRMATION
    st.divider()
    st.header("🚀 Organize Your Files")

    st.write(
        f"Destination: "
        f"{st.session_state.organizer_root}\\{OUTPUT_FOLDER}"
    )

    include_duplicates = st.checkbox(
        "Include duplicate files in organization",
        value=False,
        help="If unchecked, duplicate copies remain in their original locations."
    )

    confirm = st.checkbox(
        "I reviewed the preview and confirm moving the selected files."
    )

    if st.button(
        "📂 Organize Files Now",
        type="primary",
        disabled=not confirm
    ):

        selected_records = [
            record for record in records
            if include_duplicates or not record["Duplicate"]
        ]

        if not selected_records:

            st.warning("No files selected for organizing.")

        else:

            with st.spinner("Organizing files..."):

                moved, failed, activity = organize_files(
                    selected_records
                )

            st.session_state.organizer_activity = activity

            st.success(
                f"Successfully organized {moved} files."
            )

            if failed:
                st.warning(f"{failed} files could not be moved.")

            # Clear old scan results to avoid stale paths
            st.session_state.pop("organizer_records", None)

    # ACTIVITY REPORT
    if "organizer_activity" in st.session_state:

        st.divider()
        st.header("📋 Organization History")

        activity_df = pd.DataFrame(
            st.session_state.organizer_activity
        )

        st.dataframe(
            activity_df,
            use_container_width=True,
            hide_index=True
        )

        report = activity_df.to_csv(
            index=False
        ).encode("utf-8")

        st.download_button(
            "⬇️ Download Organizer Report",
            data=report,
            file_name="SMARTCLEAN_Organizer_Report.csv",
            mime="text/csv"
        )

else:

    st.info(
        "Enter a folder path and click Scan Files "
        "to start organizing."
    )

    st.markdown("""
    ### SMARTCLEAN Organizer Features

    - Intelligent file classification
    - Automatic folder recommendations
    - Duplicate detection using SHA-256
    - Storage category charts
    - Organization preview
    - Confirmation before moving files
    - Downloadable activity reports

    Your files are not moved during scanning.
    """)
