# CivicBridge — Societal Challenges Crowdsourcing & Collaboration Platform

A functional academic prototype for collecting societal challenges and enabling students, universities and industry representatives to collaborate on potential solutions.

## Technology
- Python + Streamlit application
- SQLite database
- Gemini AI (optional; rule-based fallback is clearly labelled)
- Plotly analytics
- CSV export for Power BI
- Git-ready source structure

## Requirements
Python 3.10 or newer is recommended.

## Run on macOS
```bash
cd Societal-Challenges-Streamlit
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements.txt
cp .env.example .env
streamlit run app.py
```
Open the local URL printed in Terminal, normally http://localhost:8501.

## First admin account
1. Register normally in the app.
2. Stop the app with Ctrl+C.
3. Run:
```bash
python admin_tools.py your-email@example.com
```
4. Start again with `streamlit run app.py`.
5. Sign in; the Admin page will now be available.

## Optional Gemini setup
Get a Gemini API key from Google AI Studio, then put it in `.env`:
```env
GEMINI_API_KEY=your_key_here
```
Restart Streamlit. Do not commit `.env` or share your API key. The app continues to work without the key using a rule-based assistant.

## Power BI
Open Analytics and download the CSV. In Power BI Desktop choose **Get Data → Text/CSV**, select `civicbridge_challenges.csv`, then load it.

## Main modules
- Account registration and login (hashed passwords)
- Challenge reporting
- Search and category/status filtering
- Support voting (one vote per account per challenge)
- Discussion and proposed solutions
- AI-assisted category/urgency/next-step suggestions
- Admin status management
- Analytics and Power BI-ready CSV export

## Important scope notes
This is a local academic prototype, not a production deployment. It does not provide identity verification, moderation at scale, geospatial mapping, file uploads, or secure public hosting. AI suggestions require human review.
