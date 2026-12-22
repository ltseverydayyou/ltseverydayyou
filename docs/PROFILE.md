# GitHub profile images

The Refresh Profile cards workflow regenerates the GitHub profile cards and contribution art every six hours. The public output is available at [GitHub Pages](https://ltseverydayyou.github.io/ltseverydayyou/).

Use the workflow's manual run option to refresh the published files between scheduled updates.

The generator uses the GitHub CLI for public repositories and the GitHub contributions calendar for activity. Run python scripts/refresh_profile.py from the repository root to regenerate the public assets locally.
