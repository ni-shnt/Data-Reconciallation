# Data Reconciliation Tool

An advanced, offline desktop application for comparing large datasets (Excel/CSV) with field mapping and rule-based logic. It helps basic and advanced users to easily verify their data with a few clicks.

## Features
- **File Support**: Excel (.xlsx) and CSV support with auto-detection.
- **Smart Mapping**: Levenshtein distance-based column mapping suggestions.
- **Flexible Rules**: Numeric tolerance, case insensitivity, etc.
- **Visual Diff**: Side-by-side comparison with color-coded results.
- **Manual Override**: Audit trail for human corrections.

## Setup

### Prerequisites
- Python 3.9+

### Installation
1. Create a virtual environment:
   ```bash
   python3 -m venv .venv
   source .venv/bin/activate  # Linux/Mac
   # .venv\Scripts\activate   # Windows
   ```

2. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

3. Run the app:
   ```bash
   python main.py
   ```
