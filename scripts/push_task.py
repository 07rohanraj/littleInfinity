"""Publish one reviewed task on the current littleInfinity feature branch."""

import re
import subprocess

ORIGIN = "https://github.com/07rohanraj/littleInfinity.git"


def git(*args: str) -> str:
    return subprocess.check_output(["git", *args], text=True).strip()


def main() -> None:
    branch = git("branch", "--show-current")
    if not re.fullmatch(r"feature/[a-z0-9][a-z0-9-]*", branch):
        raise SystemExit("Use a feature/<short-topic> branch.")
    if git("remote", "get-url", "--push", "--all", "origin") != ORIGIN:
        raise SystemExit("Unexpected push destination.")
    ref = f"refs/heads/{branch}"
    development = "refs/heads/opencode/development"
    head = git("rev-parse", "HEAD")
    refs = {
        name: sha
        for sha, name in (
            line.split()
            for line in git("ls-remote", ORIGIN, ref, development).splitlines()
        )
    }
    if refs.get(ref) == head:
        print(f"Already published {branch} {head}")
        return
    base = refs.get(ref, refs.get(development))
    if not base or git("show", "-s", "--format=%P", head) != base:
        raise SystemExit(
            "Expected one task commit above the remote branch or development."
        )
    # Pin the reviewed object so another checkout cannot change the outgoing tip.
    git(
        "push", "--no-follow-tags", "--recurse-submodules=no", "origin", f"{head}:{ref}"
    )
    if git("ls-remote", ORIGIN, ref).split() != [head, ref]:
        raise SystemExit("Remote tip could not be confirmed.")
    print(f"Published {branch} {head}")


if __name__ == "__main__":
    main()
