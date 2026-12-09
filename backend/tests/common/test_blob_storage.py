import io
import json
import urllib.error

import pytest
from django.core.exceptions import ImproperlyConfigured
from django.core.files.base import ContentFile

from apps.common import blob_storage as bs
from apps.common.blob_storage import BlobStorageError, VercelBlobStorage

TOKEN = "vercel_blob_rw_store123_secretpart"


class FakeResponse(io.BytesIO):
    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


@pytest.fixture
def calls(monkeypatch):
    seen = []

    def fake_urlopen(req, timeout=None):
        seen.append(req)
        if req.get_method() == "PUT":
            return FakeResponse(json.dumps({"pathname": "logos/1/a.png", "url": "https://x"}).encode())
        return FakeResponse(b"{}")

    monkeypatch.setattr(bs.urllib.request, "urlopen", fake_urlopen)
    return seen


def test_store_id_is_parsed_from_token_and_bad_token_rejected():
    assert VercelBlobStorage(token=TOKEN).store_id == "store123"
    with pytest.raises(ImproperlyConfigured):
        VercelBlobStorage(token="nope")


def test_url_is_public_store_url():
    s = VercelBlobStorage(token=TOKEN)
    assert s.url("logos/1/a b.png") == "https://store123.public.blob.vercel-storage.com/logos/1/a%20b.png"


def test_save_puts_file_with_auth_and_returns_pathname(calls):
    s = VercelBlobStorage(token=TOKEN)
    name = s.save("logos/1/a.png", ContentFile(b"PNGDATA"))
    req = calls[0]
    assert name == "logos/1/a.png"
    assert req.get_method() == "PUT" and req.data == b"PNGDATA"
    assert req.full_url == "https://vercel.com/api/blob/?pathname=logos%2F1%2Fa.png"
    h = {k.lower(): v for k, v in req.header_items()}
    assert h["authorization"] == f"Bearer {TOKEN}"
    assert h["x-vercel-blob-access"] == "public" and h["x-vercel-blob-store-id"] == "store123"


def test_delete_posts_url_list(calls):
    VercelBlobStorage(token=TOKEN).delete("logos/1/a.png")
    req = calls[0]
    assert req.get_method() == "POST" and req.full_url == "https://vercel.com/api/blob/delete"
    assert json.loads(req.data) == {"urls": ["https://store123.public.blob.vercel-storage.com/logos/1/a.png"]}


def test_http_error_becomes_storage_error(monkeypatch):
    def boom(req, timeout=None):
        raise urllib.error.HTTPError(req.full_url, 403, "x", {}, io.BytesIO(b'{"error":{"message":"forbidden"}}'))

    monkeypatch.setattr(bs.urllib.request, "urlopen", boom)
    with pytest.raises(BlobStorageError, match="403: forbidden"):
        VercelBlobStorage(token=TOKEN).save("a.png", ContentFile(b"x"))
