"""Authentication service."""

from sqlalchemy.orm import Session

from parsel_diagnostics.core.config import get_settings
from parsel_diagnostics.core.rbac import canonical_role, is_valid_role
from parsel_diagnostics.core.security import create_access_token, hash_password, verify_password
from parsel_diagnostics.models.fleet import Center, Tenant
from parsel_diagnostics.models.user import User


class AuthService:
  def __init__(self, db: Session) -> None:
    self.db = db

  def authenticate(self, email: str, password: str) -> User | None:
    user = self.db.query(User).filter(User.email == email, User.is_active.is_(True)).first()
    if not user or not verify_password(password, user.hashed_password):
      return None
    return user

  def login(self, email: str, password: str) -> dict | None:
    user = self.authenticate(email, password)
    if not user:
      return None
    token = create_access_token(str(user.id), user.role, user.email)
    return {
      "access_token": token,
      "token_type": "bearer",
      "role": user.role,
      "email": user.email,
      "full_name": user.full_name,
    }

  def create_user(
    self,
    email: str,
    password: str,
    full_name: str,
    role: str = "operator",
    tenant_id: str | None = None,
    center_id: str | None = None,
  ) -> User:
    if not is_valid_role(role):
      raise ValueError(f"Invalid role: {role}")
    if not tenant_id:
      if get_settings().app_env != "development":
        raise ValueError("A tenant assignment is required for every non-platform user")
    else:
      tenant = self.db.query(Tenant).filter(Tenant.tenant_id == tenant_id).first()
      if not tenant or tenant.status != "active":
        raise ValueError("Tenant does not exist or is not active")
      if center_id:
        center = self.db.query(Center).filter(
          Center.center_id == center_id,
          Center.tenant_id == tenant_id,
          Center.status == "active",
        ).first()
        if not center:
          raise ValueError("Center does not belong to the selected active tenant")
    user = User(
      email=email,
      hashed_password=hash_password(password),
      full_name=full_name,
      role=canonical_role(role),
      tenant_id=tenant_id,
      center_id=center_id,
    )
    self.db.add(user)
    self.db.commit()
    self.db.refresh(user)
    return user
