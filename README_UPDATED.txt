CAMPUSFIND UPDATED PROJECT

Run on Windows:
1. Extract this ZIP.
2. Open Command Prompt in the Campus_portal folder.
3. Run: python -m pip install -r requirements.txt
4. Run: python app.py
5. Open http://127.0.0.1:5000

The existing campus_portal.db is included. Back it up before running.
On first run, create_database() adds the new columns/tables without deleting existing users, items or claims.

New student routes: /resources, /my_resources, /skills, /my_skills, /leaderboard
Claim verification details are private to the student who posted the Found item.
Finder rewards: 50 points once when the found item is marked Returned.

Development note: app.run uses debug=True and 0.0.0.0 for local-network phone testing. Do not expose this development server to the public internet. Turn debug off before deployment.
