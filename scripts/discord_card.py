import base64
import json
import re
import urllib.request
import xml.etree.ElementTree as ET


INVITE = re.compile(r"https://(?:discord\.gg/|discord(?:app)?\.com/invite/)([A-Za-z0-9_-]+)", re.I)
AGENT = "DiscordBot (https://gitlab.com/ltseverydayyou/ltseverydayyou, 1.0)"


def open_url(url, accept):
    req = urllib.request.Request(url, headers={"User-Agent": AGENT, "Accept": accept})
    return urllib.request.urlopen(req, timeout=30)


def render(root):
    ns = "http://www.w3.org/2000/svg"
    ET.register_namespace("", ns)
    card = ET.fromstring((root / "assets/discord-server-card.svg").read_bytes())
    try:
        link = INVITE.search((root / "README.md").read_text(encoding="utf-8"))
        if not link:
            raise ValueError("No Discord invite link in README.md")
        url = f"https://discord.com/api/v10/invites/{link[1]}?with_counts=true"
        with open_url(url, "application/json") as reply:
            invite = json.load(reply)
        guild = invite["guild"]
        name = guild["name"]
        online = f"{invite['approximate_presence_count']} online"
        members = f"{invite['approximate_member_count']:,} members"
    except (OSError, KeyError, TypeError, ValueError) as err:
        print(f"Discord invite lookup failed ({err}); keeping the bundled server card.", flush=True)
    else:
        for node in card.iter(f"{{{ns}}}text"):
            value = node.text or ""
            if value.endswith(" online"):
                node.text = online
            elif value.endswith(" members"):
                node.text = members
            elif node.get("x") == "162" and node.get("y") == "58":
                node.text = name
        if guild.get("icon") and guild.get("id"):
            url = f"https://cdn.discordapp.com/icons/{guild['id']}/{guild['icon']}.png?size=128"
            try:
                with open_url(url, "image/png") as reply:
                    icon = "data:image/png;base64," + base64.b64encode(reply.read()).decode("ascii")
                for node in card.iter(f"{{{ns}}}image"):
                    node.set("href", icon)
            except OSError as err:
                print(f"Discord icon lookup failed ({err}); keeping the bundled icon.", flush=True)
        print("Refreshed the Discord server card.", flush=True)
    for node in card.iter(f"{{{ns}}}text"):
        if node.text == "Updated via GitHub Actions":
            node.text = "Updated via GitLab CI"
    return ET.tostring(card, encoding="unicode") + "\n"
