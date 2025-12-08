# set_roles.py

import firebase_admin
from firebase_admin import credentials, auth

cred = credentials.Certificate("cloud-computing-478420-802c46067c57.json") # secure issue, this is not in github repo
firebase_admin.initialize_app(cred)

def set_user_roles_by_email(email: str, roles):
  """
  roles: list of strings, e.g. ["ms1admin"], ["ms2admin", "ms3admin"]
  """
  user = auth.get_user_by_email(email)
  print(f"Found user: uid={user.uid}, email={user.email}")

  custom_claims = user.custom_claims or {}
  custom_claims["roles"] = roles

  auth.set_custom_user_claims(user.uid, custom_claims)
  print(f"Set roles for {email} to {roles}")

if __name__ == "__main__":
  # this is for custom JWT token, set roles for google email
  set_user_roles_by_email("yl5763@columbia.edu", ["ms1admin", "ms2admin", "ms3admin"])
