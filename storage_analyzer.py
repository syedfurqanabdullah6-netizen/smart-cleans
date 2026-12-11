
import streamlit as st
import pandas as pd
import os
import shutil
from pathlib import Path
from collections import defaultdict
from datetime import datetime

# PAGE CONFIGURATION
st.set_page_config(
    page_title="SMARTCLEAN Storage Analyzer",
    page_icon="🧹",
    layout="wide"
)

st.title("🧹 SMARTCLEAN")
st.subheader("📊 Smart Storage Analyzer")
st.write("Analyze your computer storage and find large files.")

st.divider()

# FILE CATEGORIES
CATEGORIES = {
    "Images": [".jpg", ".jpeg", ".png", ".gif", ".bmp", ".webp"],
    "Videos": [".mp4", ".mkv", ".avi", ".mov", ".wmv"],
    "Audio": [".mp3", ".wav", ".aac", ".flac"],
    "Documents": [".pdf", ".doc", ".docx", ".txt", ".ppt",
                  ".pptx", ".xls", ".xlsx", ".csv"],
    "Archives": [".zip", ".rar", ".7z", ".tar", ".gz"],
    "Programs": [".exe", ".msi", ".py", ".java", ".cpp"]
}


def get_category(extension):
    for category, extensions in CATEGORIES.items():
        if extension.lower() in extensions:
            return category
    return "Others"


def format_size(size):
    if size < 1024:
        return f"{size} B"
    elif size < 1024 ** 2:
        return f"{size / 1024:.2f} KB"
    elif size < 1024 ** 3:
        return f"{size / 1024**2:.2f} MB"
    return f"{size / 1024**3:.2f} GB"


# STORAGE SCANNER
def scan_storage(folder_path, progress, status):

    root = Path(folder_path)

    if not root.exists() or not root.is_dir():
        raise ValueError("Invalid folder path.")

    files = []
    folder_sizes = defaultdict(int)
    total_size = 0
    folders = 0
    errors = 0

    stack = [root]

    while stack:
        current = stack.pop()

        try:
            with os.scandir(current) as entries:
                for entry in entries:
                    try:
                        if entry.is_symlink():
                            continue

                        if entry.is_dir(follow_symlinks=False):
                            stack.append(Path(entry.path))
                            folders += 1

                        elif entry.is_file(follow_symlinks=False):

                            stat = entry.stat(follow_symlinks=False)
                            size = stat.st_size
                            path = Path(entry.path)

                            relative = path.relative_to(root)

                            folder_name = (
                                relative.parts[0]
                                if len(relative.parts) > 1
                                else "(Root files)"
                            )

                            folder_sizes[folder_name] += size
                            total_size += size

                            files.append({
                                "File Name": entry.name,
                                "File Path": str(path),
                                "Category": get_category(path.suffix),
                                "Extension": path.suffix or "No extension",
                                "Size (Bytes)": size,
                                "Size (MB)": round(size / 1024**2, 2),
                                "Modified": datetime.fromtimestamp(
                                    stat.st_mtime
                                ).strftime("%d-%m-%Y %H:%M")
                            })

                    except OSError:
                        errors += 1

        except OSError:
            errors += 1

        progress.progress(
            min(len(files) / (len(files) + len(stack) * 10 + 1), 0.99)
        )
        status.text(f"Scanning files: {len(files):,}")

    progress.progress(1.0)
    status.success("Scanning completed!")

    return {
        "files": files,
        "folder_sizes": dict(folder_sizes),
        "total_size": total_size,
        "folders": folders,
        "errors": errors
    }


# SIDEBAR
st.sidebar.title("⚙️ Settings")

folder_path = st.sidebar.text_input(
    "Select folder",
    value=str(Path.home() / "Downloads")
)

scan_button = st.sidebar.button(
    "🔍 Scan Storage",
    type="primary",
    use_container_width=True
)

# SCAN
if scan_button:

    st.session_state.pop("storage_results", None)

    progress = st.progress(0)
    status = st.empty()

    try:
        with st.spinner("Analyzing storage..."):
            results = scan_storage(
                folder_path, progress, status
            )
            st.session_state.storage_results = results

    except Exception as error:
        st.error(f"Error: {error}")


# DASHBOARD
if "storage_results" in st.session_state:

    results = st.session_state.storage_results
    df = pd.DataFrame(results["files"])

    st.success("Storage analysis ready!")

    st.header("📊 Storage Overview")

    col1, col2, col3, col4 = st.columns(4)

    col1.metric(
        "Folder Storage Used",
        format_size(results["total_size"])
    )

    col2.metric("Total Files", f"{len(df):,}")

    col3.metric("Total Folders", f"{results['folders']:,}")

    col4.metric("Scan Errors", f"{results['errors']:,}")

    # DRIVE CAPACITY
    st.divider()
    st.header("💽 Drive Capacity")

    try:
        disk = shutil.disk_usage(folder_path)

        c1, c2, c3 = st.columns(3)

        c1.metric("Drive Capacity", format_size(disk.total))
        c2.metric("Used Space", format_size(disk.used))
        c3.metric("Free Space", format_size(disk.free))

        percentage = disk.used / disk.total if disk.total else 0

        st.write(f"Drive usage: {percentage * 100:.1f}%")
        st.progress(percentage)

    except OSError:
        st.warning("Drive information unavailable.")

    # CATEGORY ANALYSIS
    st.divider()
    st.header("📁 Category Analysis")

    if not df.empty:

        category_size = (
            df.groupby("Category")["Size (MB)"]
            .sum()
            .sort_values(ascending=False)
        )

        category_count = df["Category"].value_counts()

        c1, c2 = st.columns(2)

        with c1:
            st.subheader("Storage by Category")
            st.bar_chart(category_size)

        with c2:
            st.subheader("Files by Category")
            st.bar_chart(category_count)

    # LARGE FILES
    st.divider()
    st.header("🔥 Top 10 Largest Files")

    if not df.empty:

        largest = df.nlargest(10, "Size (Bytes)")

        st.dataframe(
            largest[
                ["File Name", "Category", "Size (MB)", "File Path"]
            ],
            use_container_width=True,
            hide_index=True
        )

    # FOLDER ANALYSIS
    st.divider()
    st.header("📂 Folder Analysis")

    folder_df = pd.DataFrame(
        list(results["folder_sizes"].items()),
        columns=["Folder", "Size (Bytes)"]
    )

    if not folder_df.empty:

        folder_df["Size (MB)"] = (
            folder_df["Size (Bytes)"] / 1024**2
        ).round(2)

        folder_df = folder_df.sort_values(
            "Size (Bytes)", ascending=False
        )

        st.bar_chart(
            folder_df.set_index("Folder")["Size (MB)"]
        )

        st.dataframe(
            folder_df,
            use_container_width=True,
            hide_index=True
        )

    # SEARCH
    st.divider()
    st.header("🔎 Search Files")

    search = st.text_input("Enter file name")

    categories = (
        ["All"] + sorted(df["Category"].unique().tolist())
        if not df.empty else ["All"]
    )

    selected = st.selectbox("Select category", categories)

    filtered = df.copy()

    if search:
        filtered = filtered[
            filtered["File Name"].str.contains(
                search, case=False, na=False
            )
        ]

    if selected != "All":
        filtered = filtered[filtered["Category"] == selected]

    st.write(f"Found {len(filtered)} files")

    st.dataframe(
        filtered,
        use_container_width=True,
        hide_index=True
    )

    # DOWNLOAD REPORT
    st.divider()
    st.header("📥 Download Storage Report")

    csv = df.to_csv(index=False).encode("utf-8")

    st.download_button(
        "⬇️ Download CSV Report",
        data=csv,
        file_name="SMARTCLEAN_Storage_Report.csv",
        mime="text/csv"
    )

else:

    st.info(
        "Enter a folder path in the sidebar and click "
        "'Scan Storage' to begin."
    )

    st.markdown("""
    ### Features

    - Total folder storage
    - Drive capacity analysis
    - File category charts
    - Largest file detection
    - Folder storage analysis
    - File search and filtering
    - CSV report download

    Your files are only scanned, never deleted or modified.
    """)
