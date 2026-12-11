
import os
import hashlib

def calculate_file_hash(file_path):
    sha256 = hashlib.sha256()

    with open(file_path, "rb") as file:
        for chunk in iter(lambda: file.read(4096), b""):
            sha256.update(chunk)

    return sha256.hexdigest()


def scan_folder(folder_path):
    scanned_files = []

    for root, dirs, files in os.walk(folder_path):
        # Skip SMARTCLEAN's own folders
        dirs[:] = [
            d for d in dirs
            if d not in ["SMARTCLEAN_ARCHIVE", "reports", "__pycache__"]
        ]

        for filename in files:
            file_path = os.path.join(root, filename)

            try:
                file_hash = calculate_file_hash(file_path)
                file_size = os.path.getsize(file_path)

                scanned_files.append({
                    "name": filename,
                    "path": file_path,
                    "size": file_size,
                    "hash": file_hash
                })

            except (PermissionError, OSError):
                continue

    return scanned_files
