from fastapi import Depends
from sqlalchemy.orm import Session
from app.database import get_db

# --- LATER: AUTHENTICATION & AUTHORIZATION ---
# def get_current_user(token: str = Depends(oauth2_scheme), db: Session = Depends(get_db)):
#     """Decode JWT/session token and return the authenticated User ORM object."""
#     pass
#
# def require_admin(current_user = Depends(get_current_user)):
#     """Raise 403 Forbidden if current_user.role != UserRole.admin."""
#     pass
