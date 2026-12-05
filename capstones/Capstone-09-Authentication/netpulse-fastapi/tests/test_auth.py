from datetime import datetime, timedelta, timezone

import jwt
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

import app.main as app_main
from app.config import CORS_ALLOWED_ORIGINS, JWT_ALGORITHM, JWT_SECRET_KEY
from app.db.database import Base, get_session
from app.db.models import DeviceRow, UserRow
from app.security import DUMMY_PASSWORD_HASH, create_access_token, hash_password


@pytest.fixture
def auth_client(tmp_path, monkeypatch: pytest.MonkeyPatch):
	engine = create_engine(
		f"sqlite:///{tmp_path / 'auth-test.db'}",
		connect_args={"check_same_thread": False},
	)
	Base.metadata.create_all(bind=engine)
	session_factory = sessionmaker(engine, autoflush=False, autocommit=False)

	def override_get_session():
		with session_factory() as session:
			try:
				yield session
				session.commit()
			except Exception:
				session.rollback()
				raise

	monkeypatch.setattr(app_main, "engine", engine)
	monkeypatch.setitem(
		app_main.app.dependency_overrides,
		get_session,
		override_get_session,
	)
	try:
		with TestClient(app_main.app, raise_server_exceptions=False) as client:
			yield client, session_factory
	finally:
		app_main.app.dependency_overrides.clear()
		engine.dispose()


def add_user(
	session_factory: sessionmaker[Session],
	username: str,
	password: str = "test-password-only",
	role: str = "viewer",
	*,
	is_active: bool = True,
	hashed_password: str | None = None,
) -> int:
	user = UserRow(
		username=username,
		hashed_password=hashed_password or hash_password(password),
		role=role,
		is_active=is_active,
	)
	with session_factory() as session:
		session.add(user)
		session.commit()
		return user.user_id


def bearer(token: str) -> dict[str, str]:
	return {"Authorization": f"Bearer {token}"}


def login(client: TestClient, username: str, password: str) -> str:
	response = client.post(
		"/auth/login",
		json={"username": username, "password": password},
	)
	assert response.status_code == 200
	return response.json()["access_token"]


def assert_security_headers(response) -> None:
	assert response.headers["X-Content-Type-Options"] == "nosniff"
	assert response.headers["X-Frame-Options"] == "DENY"
	assert response.headers["Referrer-Policy"] == "strict-origin-when-cross-origin"


def test_login_and_profile_return_only_safe_user_fields(auth_client) -> None:
	client, session_factory = auth_client
	add_user(session_factory, "viewer-one", role="viewer")

	login_response = client.post(
		"/auth/login",
		json={"username": "viewer-one", "password": "test-password-only"},
	)
	assert login_response.status_code == 200
	assert login_response.json()["token_type"] == "bearer"
	assert login_response.json()["expires_in"] == 1800
	assert set(login_response.json()) == {"access_token", "token_type", "expires_in"}

	profile = client.get("/auth/me", headers=bearer(login_response.json()["access_token"]))
	assert profile.status_code == 200
	assert profile.json()["username"] == "viewer-one"
	assert profile.json()["role"] == "viewer"
	assert set(profile.json()) == {
		"user_id", "username", "role", "is_active", "created_at"
	}
	assert "hashed_password" not in profile.json()
	assert_security_headers(profile)


@pytest.mark.parametrize(
	("username", "password"),
	[("missing-user", "wrong-password"), ("existing-user", "wrong-password")],
)
def test_login_failures_are_generic_and_use_bearer_challenge(
	auth_client, username: str, password: str,
) -> None:
	client, session_factory = auth_client
	add_user(session_factory, "existing-user")

	response = client.post(
		"/auth/login",
		json={"username": username, "password": password},
	)
	assert response.status_code == 401
	assert response.headers["WWW-Authenticate"] == "Bearer"
	assert response.json() == {"detail": "Invalid username or password"}
	assert password not in response.text
	assert_security_headers(response)


def test_unknown_username_uses_dummy_password_hash(
	auth_client, monkeypatch: pytest.MonkeyPatch,
) -> None:
	from app.routes import auth as auth_routes

	client, _session_factory = auth_client
	verified: list[tuple[str, str | None]] = []
	monkeypatch.setattr(
		auth_routes,
		"verify_password",
		lambda password, encoded_hash: verified.append((password, encoded_hash)) or False,
	)

	response = client.post(
		"/auth/login",
		json={"username": "unknown-user", "password": "private-test-password"},
	)
	assert response.status_code == 401
	assert verified == [("private-test-password", DUMMY_PASSWORD_HASH)]


def test_malformed_stored_password_hash_is_rejected_without_server_error(auth_client) -> None:
	client, session_factory = auth_client
	add_user(
		session_factory,
		"malformed-user",
		hashed_password="not-a-pwdlib-hash",
	)

	response = client.post(
		"/auth/login",
		json={"username": "malformed-user", "password": "test-password-only"},
	)
	assert response.status_code == 401
	assert response.json() == {"detail": "Invalid username or password"}


def test_protected_routes_reject_missing_expired_tampered_and_incomplete_tokens(
	auth_client,
) -> None:
	client, session_factory = auth_client
	add_user(session_factory, "token-user")
	now = datetime.now(timezone.utc)
	expired = create_access_token("token-user", expires_delta=timedelta(seconds=-5))
	tampered = jwt.encode(
		{"sub": "token-user", "iat": now, "exp": now + timedelta(minutes=5)},
		"wrong-test-signing-key-that-is-not-the-configured-secret",
		algorithm=JWT_ALGORITHM,
	)
	incomplete = jwt.encode(
		{"sub": "token-user", "iat": now},
		JWT_SECRET_KEY,
		algorithm=JWT_ALGORITHM,
	)

	responses = [
		client.get("/devices"),
		client.get("/auth/me", headers=bearer(expired)),
		client.get("/auth/me", headers=bearer(tampered)),
		client.get("/auth/me", headers=bearer(incomplete)),
	]
	for response in responses:
		assert response.status_code == 401
		assert response.headers["WWW-Authenticate"] == "Bearer"
		assert_security_headers(response)


def test_inactive_and_deleted_users_are_rejected(auth_client) -> None:
	client, session_factory = auth_client
	add_user(session_factory, "inactive-user", is_active=False)
	inactive_login = client.post(
		"/auth/login",
		json={"username": "inactive-user", "password": "test-password-only"},
	)
	assert inactive_login.status_code == 401

	user_id = add_user(session_factory, "deleted-user")
	token = login(client, "deleted-user", "test-password-only")
	with session_factory() as session:
		session.delete(session.get(UserRow, user_id))
		session.commit()
	assert client.get("/auth/me", headers=bearer(token)).status_code == 401


def test_viewer_reads_and_cannot_write_while_admin_can_write(auth_client) -> None:
	client, session_factory = auth_client
	add_user(session_factory, "viewer", role="viewer")
	add_user(session_factory, "admin", role="admin")
	with session_factory() as session:
		device = DeviceRow(
			name="Existing router",
			device_type="router",
			ip_address="192.0.2.90",
			status="online",
		)
		session.add(device)
		session.commit()
		device_id = device.device_id
	viewer_token = login(client, "viewer", "test-password-only")
	admin_token = login(client, "admin", "test-password-only")

	for path in (
		"/devices",
		"/devices/summary",
		f"/devices/{device_id}",
		"/alerts",
		"/analytics/devices",
	):
		assert client.get(path, headers=bearer(viewer_token)).status_code == 200

	viewer_create = client.post(
		"/devices",
		headers=bearer(viewer_token),
		json={"name": "Viewer router", "device_type": "router", "ip_address": "192.0.2.91"},
	)
	viewer_update = client.patch(
		f"/devices/{device_id}/status",
		headers=bearer(viewer_token),
		json={"status": "offline"},
	)
	assert viewer_create.status_code == viewer_update.status_code == 403
	assert viewer_create.json() == viewer_update.json() == {
		"detail": "Insufficient permissions"
	}
	assert_security_headers(viewer_create)
	with session_factory() as session:
		assert session.get(DeviceRow, device_id).status == "online"

	admin_create = client.post(
		"/devices",
		headers=bearer(admin_token),
		json={"name": "Admin router", "device_type": "router", "ip_address": "192.0.2.92"},
	)
	assert admin_create.status_code == 201
	admin_update = client.patch(
		f"/devices/{device_id}/status",
		headers=bearer(admin_token),
		json={"status": "offline"},
	)
	assert admin_update.status_code == 200


def test_authorization_uses_current_database_role(auth_client) -> None:
	client, session_factory = auth_client
	user_id = add_user(session_factory, "role-change", role="admin")
	token = login(client, "role-change", "test-password-only")
	with session_factory() as session:
		user = session.get(UserRow, user_id)
		user.role = "viewer"
		session.commit()

	response = client.post(
		"/devices",
		headers=bearer(token),
		json={"name": "Now forbidden", "device_type": "router", "ip_address": "192.0.2.93"},
	)
	assert response.status_code == 403


def test_health_docs_and_login_remain_public(auth_client) -> None:
	client, _session_factory = auth_client
	assert client.get("/health").status_code == 200
	assert client.get("/docs").status_code == 200
	assert client.get("/openapi.json").status_code == 200
	assert client.post("/auth/login").status_code == 422


def test_invalid_login_validation_never_echoes_credentials(auth_client) -> None:
	client, _session_factory = auth_client
	password = "private-validation-test-password"
	response = client.post("/auth/login", json={"username": "", "password": password})
	assert response.status_code == 422
	assert response.json() == {"detail": "Invalid login request"}
	assert password not in response.text
	assert_security_headers(response)


def test_validation_bounds_and_response_security_headers(auth_client) -> None:
	client, session_factory = auth_client
	add_user(session_factory, "validation-admin", role="admin")
	token = login(client, "validation-admin", "test-password-only")
	too_long_search = client.get(
		"/devices",
		params={"search": "x" * 101},
		headers=bearer(token),
	)
	invalid_create = client.post(
		"/devices",
		headers=bearer(token),
		json={"name": "Invalid IP", "device_type": "router", "ip_address": "bad-ip"},
	)
	assert too_long_search.status_code == invalid_create.status_code == 422
	for response in (client.get("/health"), too_long_search, invalid_create):
		assert_security_headers(response)


def test_unexpected_errors_are_generic_and_include_security_headers(
	auth_client, monkeypatch: pytest.MonkeyPatch,
) -> None:
	from app.services.device_service import DeviceService

	client, session_factory = auth_client
	add_user(session_factory, "error-admin", role="admin")
	token = login(client, "error-admin", "test-password-only")

	def fail_list(*_args, **_kwargs):
		raise RuntimeError("private implementation detail")

	monkeypatch.setattr(DeviceService, "list", fail_list)
	response = client.get("/devices", headers=bearer(token))
	assert response.status_code == 500
	assert response.json() == {"detail": "Internal server error"}
	assert "private implementation detail" not in response.text
	assert_security_headers(response)


def test_cors_preflight_allows_only_configured_frontend_origins(auth_client) -> None:
	client, _session_factory = auth_client
	for origin in ("http://localhost:5173", "http://127.0.0.1:5173"):
		assert origin in CORS_ALLOWED_ORIGINS
		preflight = client.options(
			"/devices",
			headers={
				"Origin": origin,
				"Access-Control-Request-Method": "POST",
				"Access-Control-Request-Headers": "authorization,content-type,x-request-id",
			},
		)
		assert preflight.status_code == 200
		assert preflight.headers["Access-Control-Allow-Origin"] == origin
		assert "POST" in preflight.headers["Access-Control-Allow-Methods"]
		assert "authorization" in preflight.headers["Access-Control-Allow-Headers"].lower()
		assert_security_headers(preflight)

	blocked = client.get("/health", headers={"Origin": "https://untrusted.example"})
	assert blocked.status_code == 200
	assert "Access-Control-Allow-Origin" not in blocked.headers


def test_login_does_not_log_password_or_hash(auth_client, capfd: pytest.CaptureFixture[str]) -> None:
	client, session_factory = auth_client
	password = "do-not-log-this-password"
	add_user(session_factory, "logging-viewer", password=password)
	response = client.post(
		"/auth/login",
		json={"username": "logging-viewer", "password": password},
	)
	assert response.status_code == 200
	log_output = capfd.readouterr().err
	assert password not in log_output
	assert "$argon2" not in log_output