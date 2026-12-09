"""Plan step 5 / AC 7: E4-E5."""
import pytest
from django.core.files.base import ContentFile
from django.core.files.storage import default_storage
from django.core.files.uploadedfile import SimpleUploadedFile

from tests.conftest import msg
from tests.contract.shapes import PROFILE, check
from tests.factories import UserFactory

pytestmark = pytest.mark.django_db

# 1x1 transparent PNG
PNG = (b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01\x00\x00\x00\x01\x08\x06\x00\x00\x00\x1f\x15\xc4\x89"
       b"\x00\x00\x00\x0bIDATx\x9cc`\x00\x02\x00\x00\x05\x00\x01z^\xab?\x00\x00\x00\x00IEND\xaeB`\x82")


def png(name="logo.png"):
    return SimpleUploadedFile(name, PNG, content_type="image/png")


def test_get_profile_shape_empty_strings(auth_client, user):
    r = auth_client.get("/api/profile")
    assert r.status_code == 200
    body = r.json()
    check(body, PROFILE)
    assert body["id"] == str(user.pk)
    assert body["email"] == user.email and body["companyName"] == user.company_name
    assert body["phone"] == "" and body["address"] == "" and body["logo"] == ""


def test_patch_text_fields_multipart(auth_client, user):
    r = auth_client.patch("/api/profile", {"companyName": "Нова СТО", "phone": "+380501234567",
                                           "address": "Київ"}, format="multipart")
    assert r.status_code == 200
    check(r.json(), PROFILE)
    assert (r.json()["companyName"], r.json()["phone"], r.json()["address"]) == \
        ("Нова СТО", "+380501234567", "Київ")
    user.refresh_from_db()
    assert user.company_name == "Нова СТО"


def test_patch_email(auth_client, user):
    r = auth_client.patch("/api/profile", {"email": "changed@example.com"}, format="multipart")
    assert r.status_code == 200 and r.json()["email"] == "changed@example.com"


def test_patch_email_taken_is_400(auth_client, other_user):
    r = auth_client.patch("/api/profile", {"email": other_user.email.upper()}, format="multipart")
    assert r.status_code == 400
    assert msg(r)


def test_upload_logo_stored_and_absolute_url(auth_client, user):
    r = auth_client.patch("/api/profile", {"logo": png()}, format="multipart")
    assert r.status_code == 200
    assert r.json()["logo"].startswith(("http://", "https://"))
    user.refresh_from_db()
    assert user.logo.name.startswith(f"logos/{user.pk}/")
    assert user.logo.name.endswith("logo.png")
    assert default_storage.exists(user.logo.name)
    # and GET returns the same absolute url
    assert auth_client.get("/api/profile").json()["logo"] == r.json()["logo"]


def test_replacing_logo_deletes_old_file(auth_client, user):
    auth_client.patch("/api/profile", {"logo": png("a.png")}, format="multipart")
    user.refresh_from_db()
    old = user.logo.name
    auth_client.patch("/api/profile", {"logo": png("b.png")}, format="multipart")
    user.refresh_from_db()
    assert user.logo.name != old and user.logo.name.endswith("b.png")
    assert not default_storage.exists(old)
    assert default_storage.exists(user.logo.name)


def test_remove_logo_deletes_file(auth_client, user):
    auth_client.patch("/api/profile", {"logo": png()}, format="multipart")
    user.refresh_from_db()
    name = user.logo.name
    r = auth_client.patch("/api/profile", {"removeLogo": "true"}, format="multipart")
    assert r.status_code == 200 and r.json()["logo"] == ""
    assert not default_storage.exists(name)
    user.refresh_from_db()
    assert not user.logo


def test_invalid_image_is_400(auth_client, user):
    bad = SimpleUploadedFile("evil.txt", b"hello world", content_type="text/plain")
    r = auth_client.patch("/api/profile", {"logo": bad}, format="multipart")
    assert r.status_code == 400
    assert msg(r)
    user.refresh_from_db()
    assert not user.logo


def test_patch_does_not_touch_other_users(auth_client, other_user):
    auth_client.patch("/api/profile", {"companyName": "Hacked", "phone": "1"}, format="multipart")
    other_user.refresh_from_db()
    assert other_user.company_name == "СТО Чужий" and other_user.phone == ""


def test_profile_returns_only_own_data(other_client, other_user, user):
    assert other_client.get("/api/profile").json()["id"] == str(other_user.pk)
