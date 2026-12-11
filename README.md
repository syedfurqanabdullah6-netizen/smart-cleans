# SMARTCLEAN

SMARTCLEAN is a Python web application built with Streamlit and Pandas. It lets users upload supported files and view basic file metadata, duplicate filenames, file-type summaries, storage statistics, and a downloadable CSV report.

## Current features

- Dashboard with file count, duplicate filename count, and uploaded-file size total
- Upload multiple PDF, DOCX, TXT, JPG, JPEG, and PNG files
- View uploaded file names, MIME types, and sizes
- Identify repeated filenames within the current upload session
- View a summary chart by file type
- Download a CSV report

## Important scope notes

- Despite the original interface subtitle, this version does **not** use AI.
- It analyzes file metadata only; it does not inspect document contents.
- Duplicate detection compares filenames, not file contents.
- It does not delete, move, or modify files on your computer.
- Uploaded file metadata is held in Streamlit session state and is temporary; it is not a permanent database.

## Requirements

- Python 3.10 or newer
- Packages listed in `requirements.txt`

## Run locally

Open a terminal in this project folder and run:

```bash
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

Then open the local URL printed by Streamlit, usually:

`http://localhost:8501`

## Project files

- `app.py` — main Streamlit application (run this file)
- `app1.py` — second copy of the original application
- `requirements.txt` — Python dependencies
- `.gitignore` — excludes virtual environments, caches, and local secrets from Git
- `README.md` — project documentation

## GitHub backup

To save changes after uploading this folder to a GitHub repository:

```bash
git add .
git commit -m "Describe your changes"
git push
```

Do not commit passwords, API keys, `.env` files, or `.streamlit/secrets.toml`.
