import argparse
import json
from pathlib import Path

from snake_gif import render as snake_gif
from discord_card import render as discord_card
from github_data import collect
from profile_svg import activity_card, language_card, snake_card, streak_card


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", default="public")
    args = parser.parse_args()
    root = Path(__file__).resolve().parent.parent
    config = json.loads((root / "profile.json").read_text())
    data = collect(config)
    files = {
        "streak.svg": streak_card(data),
        "languages.svg": language_card(data),
        "activity.svg": activity_card(data),
        "snake.svg": snake_card(data),
        "discord-server-card.svg": discord_card(root),
        "activity.json": json.dumps(data, indent=2) + "\n",
        "index.html": '<!doctype html><meta charset="utf-8"><title>GitHub profile assets</title>'
        + ''.join(f'<p><img src="{name}.svg" alt="GitHub {name}"></p>' for name in ("streak", "languages", "activity")) + '<p><img src="snake.gif" alt="Animated contribution snake"></p>',
    }
    out = root / args.output
    out.mkdir(parents=True, exist_ok=True)
    for name, content in files.items():
        (out / name).write_text(content, encoding="utf-8")
    (out / "snake.gif").write_bytes(snake_gif(data))
    print(f"Generated GitHub profile assets: {data['projects']} public projects, {data['events']} events.")


if __name__ == "__main__":
    main()
