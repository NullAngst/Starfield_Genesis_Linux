"""Downloads a file over HTTPS. The only module that uses the network directly."""

import os
import ssl
import urllib.error
import urllib.request
from pathlib import Path

from genesis_linux.constants import APP_ID

_TIMEOUT = 60
_CHUNK = 256 * 1024
# The Python inside the AppImage looks for certificates where Ubuntu keeps them, and other
# distros keep them elsewhere.
_CA_BUNDLES = (
    "/etc/ssl/certs/ca-certificates.crt",
    "/etc/pki/tls/certs/ca-bundle.crt",
    "/etc/ssl/ca-bundle.pem",
    "/etc/ssl/cert.pem",
    "/var/lib/ca-certificates/ca-bundle.pem",
)


class FetchError(Exception):
    """The download failed, in words that make sense in the window."""


class Cancelled(Exception):
    """The user stopped it."""


def _context():
    if os.environ.get("SSL_CERT_FILE"):
        return ssl.create_default_context()
    for bundle in _CA_BUNDLES:
        if os.path.isfile(bundle):
            return ssl.create_default_context(cafile=bundle)
    return ssl.create_default_context()


def _open(url):
    if not url.startswith("https://"):
        raise FetchError(f"{url} is not an https address")
    request = urllib.request.Request(url, headers={"User-Agent": APP_ID})
    try:
        return urllib.request.urlopen(request, timeout=_TIMEOUT, context=_context())
    except urllib.error.HTTPError as error:
        raise FetchError(f"{url} answered with error {error.code}") from error
    except (urllib.error.URLError, OSError) as error:
        raise FetchError(f"{url} could not be reached: {getattr(error, 'reason', error)}") from error


def read_text(url):
    with _open(url) as response:
        return response.read(1024 * 1024).decode("utf-8", "replace")


def download(url, target, progress=None, cancelled=None):
    """Saves url as target. The old file stays in place until the new one is complete."""
    target = Path(target)
    target.parent.mkdir(parents=True, exist_ok=True)
    partial = target.with_name(target.name + ".part")
    done = 0
    try:
        with _open(url) as response, open(partial, "wb") as out:
            total = int(response.headers.get("Content-Length") or 0)
            while True:
                if cancelled and cancelled():
                    raise Cancelled()
                try:
                    chunk = response.read(_CHUNK)
                except OSError as error:
                    raise FetchError(f"the connection dropped: {error}") from error
                if not chunk:
                    break
                out.write(chunk)
                done += len(chunk)
                if progress:
                    progress(done, total)
        if total and done != total:
            raise FetchError(f"the download stopped at {done} of {total} bytes")
        partial.replace(target)
    finally:
        partial.unlink(missing_ok=True)
    return target
