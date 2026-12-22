"""Compatibility import for older profile generation commands."""
if __package__:
    from .github_data import collect
else:
    from github_data import collect

__all__ = ["collect"]
