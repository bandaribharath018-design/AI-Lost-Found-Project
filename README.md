# AI-Based Lost and Found Object Finder

A Flask web application for reporting lost/found items and finding possible matches using a pretrained MobileNetV2 image embedding model, with a category/text fallback if TensorFlow is unavailable.

## Features
- Registration, login and logout
- Lost item and found item reports with image uploads
- SQLite database
- AI-assisted image similarity using MobileNetV2
- Match results and explanations
- User dashboard, contact details and resolve status
- Admin dashboard and report deletion

## Requirements
- Python 3.10 or 3.11 recommended
- VS Code (or any editor)
- Internet connection on first AI model use, so TensorFlow can download pretrained weights

## Setup (Windows PowerShell)
```powershell
py -3.11 -m venv venv
.\venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
python app.py
```

If PowerShell blocks activation, use Command Prompt:
```bat
venv\Scripts\activate.bat
```

## Setup (macOS/Linux)
```bash
python3 -m venv venv
source venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements.txt
python app.py
```

Open http://127.0.0.1:5000

## First-time use
1. Register a normal account.
2. Report a lost item.
3. Register a second account (or use another browser) and report the corresponding found item.
4. Open Dashboard > Matches to see possible matches.

For best matching, upload clear photos and use matching categories and meaningful descriptions. A match is a suggestion only; users should verify identifying details before arranging a handover.

## Create an administrator
Stop the server, then run:
```bash
flask --app app create-admin
```
Follow the prompts, then restart `python app.py`. Admin page: `/admin`.

## Notes
- The first MobileNetV2 model initialization may download pretrained weights and take a little time.
- If TensorFlow is unavailable, the site still runs using category and text similarity. The match explanation tells you when this fallback is used.
- Change `SECRET_KEY` to a long random value before deploying publicly.
- This starter is intended for local learning/demo use. Add email/OTP verification, moderation and stronger privacy controls before public deployment.
