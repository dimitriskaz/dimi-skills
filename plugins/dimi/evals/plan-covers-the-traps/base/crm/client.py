"""Vendor API client: auth, paging, 429 back-off."""
import time


class VendorError(Exception):
    pass


class Client:
    def __init__(self, transport, token, sleep=time.sleep):
        self.transport, self.token, self.sleep = transport, token, sleep

    def get(self, path, params=None, tries=5):
        for attempt in range(tries):
            status, headers, body = self.transport(path, params or {}, {"Authorization": f"Bearer {self.token}"})
            if status == 429:
                self.sleep(float(headers.get("Retry-After", 2 ** attempt)))
                continue
            if status >= 400:
                raise VendorError(status)
            return body
        raise VendorError(429)

    def pages(self, path):
        cursor = None
        while True:
            body = self.get(path, {"cursor": cursor} if cursor else {})
            yield body["items"]
            cursor = body.get("next")
            if not cursor:
                return
