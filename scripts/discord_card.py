import base64
import json
import urllib.error
import urllib.request
import xml.etree.ElementTree as ET


def render(root):
    ns = "http://www.w3.org/2000/svg"
    ET.register_namespace("", ns)
    card = ET.fromstring((root / "assets/discord-server-card.svg").read_text())
    try:
        url = "https://discord.com/api/v10/invites/zzjYhtMGFD?with_counts=true"
        with urllib.request.urlopen(url, timeout=30) as reply:
            invite = json.load(reply)
        for node in card.iter(f"{{{ns}}}text"):
            value = node.text or ""
            if value.endswith(" online"):
                node.text = f"{invite['approximate_presence_count']} online"
            elif value.endswith(" members"):
                node.text = f"{invite['approximate_member_count']:,} members"
            elif node.get("x") == "162" and node.get("y") == "58":
                node.text = invite["guild"]["name"]
        guild = invite["guild"]
        if guild.get("icon"):
            url = f"https://cdn.discordapp.com/icons/{guild['id']}/{guild['icon']}.png?size=128"
            with urllib.request.urlopen(url, timeout=30) as reply:
                icon = "data:image/png;base64," + base64.b64encode(reply.read()).decode()
            for node in card.iter(f"{{{ns}}}image"):
                node.set("href", icon)
    except (urllib.error.URLError, TimeoutError, KeyError, ValueError):
        print("Discord invite unavailable; keeping the bundled server card.", flush=True)
    for node in card.iter(f"{{{ns}}}text"):
        if node.text == "Updated via GitHub Actions":
            node.text = "Updated via GitLab CI"
    return ET.tostring(card, encoding="unicode") + "\n"
