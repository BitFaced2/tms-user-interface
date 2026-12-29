import json
import urllib.request
import urllib.error
import xml.etree.ElementTree as ET
from urllib.parse import quote, urlencode


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        raise urllib.error.HTTPError(req.full_url, code, "Control endpoints must not redirect.", headers, fp)


def fetch(url, payload=None, key=None, timeout=3):
    headers = {"User-Agent": "TMS-User-Interface/0.1", "Connection": "close"}
    if key:
        headers["Authorization"] = f"Bearer {key}"
    data = None
    if payload is not None:
        data = json.dumps(payload).encode("utf-8")
        headers["Content-Type"] = "application/json"
    request = urllib.request.Request(url, data=data, headers=headers)
    # Local broadcast control must not inherit a workstation's HTTP proxy.
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}), NoRedirect())
    with opener.open(request, timeout=timeout) as response:
        result = response.read(1_048_577)
        if len(result) > 1_048_576:
            raise ValueError("Response was too large.")
        return result


class Connections:
    def __init__(self, settings):
        self.settings = settings

    def playout(self):
        # Preserve the supplied script's URL encoding: command spaces are %20, not +.
        query = urlencode({"c": "GET CURRENT PLAYER POSITION_MS"}, quote_via=quote)
        return fetch(f"{self.settings.playout_url}?{query}").decode("utf-8", errors="replace").strip()

    def signal(self, state, source_ok):
        # The fixed legacy field keeps normal-operation receivers from 0.1.x compatible.
        data = fetch(self.settings.receiver_url.rstrip("/") + "/signal", {"state": state, "source_ok": source_ok, "test_mode": False}, self.settings.connection_key)
        response = json.loads(data)
        if response.get("protocol") != 1 or not response.get("accepted"):
            raise ValueError("The receiver did not acknowledge this signal.")
        return response

    def status_xml(self):
        data = fetch(self.settings.vmix_url)
        if b"<!DOCTYPE" in data.upper() or b"<!ENTITY" in data.upper():
            raise ValueError("Unexpected XML declaration.")
        root = ET.fromstring(data)
        if root.tag != "vmix" or not root.findtext("active"):
            raise ValueError("The address did not return vMix status.")
        return root

    def vmix(self):
        root = self.status_xml()
        active = root.findtext("active")
        inputs = {node.get("number"): node for node in root.findall("./inputs/input")}
        if self.settings.ads_input not in inputs or self.settings.studio_input not in inputs:
            raise ValueError("The configured ads or studio input does not exist in vMix.")
        current = inputs.get(active)
        ad_node = inputs.get(self.settings.ads_input) if active == self.settings.ads_input else None
        ad = None if ad_node is None else {"pos": int(ad_node.get("position", "0")), "dur": int(ad_node.get("duration", "0")), "state": ad_node.get("state"), "title": ad_node.get("title")}
        return {"active": active, "title": current.get("title") if current is not None else None, "ad": ad}

    def input_title(self, input_number):
        for node in self.status_xml().findall("./inputs/input"):
            if node.get("number") == input_number:
                return node.get("title")
        return None

    def command(self, function, **params):
        query = urlencode({"Function": function, **params})
        fetch(f"{self.settings.vmix_url}?{query}")

    def switch(self, input_number):
        self.command("Fade", Input=input_number, Duration=500)
