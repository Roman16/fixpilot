"""Django file storage backed by Vercel Blob (public store), talking to its REST API with plain HTTP.

Enabled in settings when BLOB_READ_WRITE_TOKEN is set. Files are stored under their upload path
(e.g. ``logos/<userId>/<timestamp>-name.png``) and served from the store's public URL.
"""
import json
import urllib.error
import urllib.request
from urllib.parse import quote, urlencode

from django.core.exceptions import ImproperlyConfigured
from django.core.files.storage import Storage
from django.utils.deconstruct import deconstructible

API_URL = "https://vercel.com/api/blob"
API_VERSION = "13"
TIMEOUT = 30


class BlobStorageError(OSError):
    pass


@deconstructible
class VercelBlobStorage(Storage):
    def __init__(self, token=None, api_url=API_URL):
        from django.conf import settings

        self.token = token or getattr(settings, "BLOB_READ_WRITE_TOKEN", "")
        self.api_url = api_url
        parts = self.token.split("_")  # vercel_blob_rw_<storeId>_<random>
        if len(parts) < 5 or not parts[3]:
            raise ImproperlyConfigured("BLOB_READ_WRITE_TOKEN has an unexpected format.")
        self.store_id = parts[3]

    def _headers(self, **extra):
        return {"authorization": f"Bearer {self.token}", "x-api-version": API_VERSION,
                "x-vercel-blob-store-id": self.store_id, **extra}

    def _request(self, req):
        try:
            with urllib.request.urlopen(req, timeout=TIMEOUT) as response:  # noqa: S310 - fixed https URL
                return json.loads(response.read() or b"{}")
        except urllib.error.HTTPError as exc:
            try:
                message = json.loads(exc.read()).get("error", {}).get("message", "")
            except Exception:  # noqa: BLE001 - body is best-effort
                message = ""
            raise BlobStorageError(f"Vercel Blob {exc.code}: {message}") from exc
        except urllib.error.URLError as exc:
            raise BlobStorageError(f"Vercel Blob unreachable: {exc.reason}") from exc

    def _save(self, name, content):
        content.seek(0)
        headers = self._headers(**{"x-vercel-blob-access": "public", "x-add-random-suffix": "0",
                                   "x-allow-overwrite": "0"})
        content_type = getattr(content, "content_type", None)
        if content_type:
            headers["x-content-type"] = content_type
        req = urllib.request.Request(f"{self.api_url}/?{urlencode({'pathname': name})}", data=content.read(),
                                     headers=headers, method="PUT")
        return self._request(req)["pathname"]

    def delete(self, name):
        if not name:
            return
        req = urllib.request.Request(f"{self.api_url}/delete", data=json.dumps({"urls": [self.url(name)]}).encode(),
                                     headers=self._headers(**{"content-type": "application/json"}), method="POST")
        self._request(req)

    def exists(self, name):
        return False  # names are unique (timestamped) and overwrite is disabled server-side

    def url(self, name):
        return f"https://{self.store_id}.public.blob.vercel-storage.com/{quote(name)}"

    def _open(self, name, mode="rb"):
        raise NotImplementedError("Files are served from their public Blob URL.")
