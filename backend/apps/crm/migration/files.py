"""Copy logos from their old (Vercel Blob) URL into the configured storage."""
import re
import urllib.request
from urllib.parse import urlparse

from django.core.files.base import ContentFile

from apps.accounts.models import logo_upload_to


def copy_logo(user, url):
    """Downloads `url`, stores it as logos/{userId}/..., returns the new storage name."""
    if urlparse(url).scheme not in ("http", "https"):
        raise ValueError(f"unsupported logo URL {url!r}")
    with urllib.request.urlopen(url, timeout=30) as response:  # noqa: S310 - scheme checked above
        content = response.read()
    filename = re.sub(r"[?#].*$", "", url.rstrip("/").rsplit("/", 1)[-1]) or "logo"
    user.logo.save(filename, ContentFile(content), save=False)
    return user.logo.name
