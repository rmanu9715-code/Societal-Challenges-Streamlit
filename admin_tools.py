import argparse
from database import init_db, promote_admin

parser = argparse.ArgumentParser(description="Promote an existing CivicBridge user to Admin.")
parser.add_argument("email", help="Email address of an already registered user")
args = parser.parse_args()
init_db()
count = promote_admin(args.email)
if count:
    print(f"Admin role granted to {args.email}.")
else:
    print("No user found with that email. Register in the app first.")
