#!/usr/bin/env python3
import argparse
import datetime as dt
import json
import pathlib
import re
import shutil
import subprocess
import sys
import tempfile


ROOT = pathlib.Path(__file__).resolve().parents[1]
UPSTREAM_URL = "https://github.com/obra/superpowers.git"
VENDOR_DIR = ROOT / "vendor" / "superpowers"
METADATA_FILE = VENDOR_DIR / ".manual-superpowers.json"


def run(cmd, cwd=ROOT, capture=True):
    result = subprocess.run(
        cmd,
        cwd=cwd,
        text=True,
        stdout=subprocess.PIPE if capture else None,
        stderr=subprocess.PIPE if capture else None,
        check=False,
    )
    if result.returncode != 0:
        message = f"command failed ({result.returncode}): {' '.join(cmd)}"
        if capture:
            message += f"\nstdout:\n{result.stdout}\nstderr:\n{result.stderr}"
        raise RuntimeError(message)
    return result.stdout.strip() if capture else ""


def latest_upstream_commit():
    output = run(["git", "ls-remote", UPSTREAM_URL, "HEAD"])
    first = output.splitlines()[0].split()[0]
    if not re.fullmatch(r"[0-9a-f]{40}", first):
        raise RuntimeError(f"unexpected ls-remote output: {output}")
    return first


def read_metadata():
    if not METADATA_FILE.exists():
        return {}
    return json.loads(METADATA_FILE.read_text())


def copy_upstream(commit):
    with tempfile.TemporaryDirectory(prefix="manual-superpowers-") as tmp:
        clone_dir = pathlib.Path(tmp) / "superpowers"
        run(["git", "clone", "--depth", "1", UPSTREAM_URL, str(clone_dir)])
        actual_commit = run(["git", "rev-parse", "HEAD"], cwd=clone_dir)
        if actual_commit != commit:
            raise RuntimeError(f"upstream moved during clone: {commit} -> {actual_commit}")
        if not (clone_dir / "skills").is_dir():
            raise RuntimeError("upstream repository does not contain a skills directory")
        if VENDOR_DIR.exists():
            shutil.rmtree(VENDOR_DIR)
        shutil.copytree(
            clone_dir,
            VENDOR_DIR,
            ignore=shutil.ignore_patterns(".git"),
        )


def frontmatter_and_body(skill_file):
    text = skill_file.read_text()
    match = re.match(r"---\n(.*?)\n---\n", text, re.S)
    if not match:
        raise RuntimeError(f"missing frontmatter: {skill_file}")
    return match.group(1), text[match.end() :]


def skill_name(frontmatter, skill_file):
    match = re.search(r"^name:\s*(.+)$", frontmatter, re.M)
    if not match:
        raise RuntimeError(f"missing name: {skill_file}")
    return match.group(1).strip().strip("\"'")


def manual_description(name):
    if name == "using-superpowers":
        return (
            "Use only when the user explicitly asks to use Superpowers itself, "
            "asks how Superpowers skills should be used, or invokes "
            "$superpowers:using-superpowers / $using-superpowers. Do not use "
            "at conversation start implicitly."
        )
    return (
        f"Use only when the user explicitly asks to use Superpowers {name} "
        f"or explicitly invokes $superpowers:{name} / ${name}. Do not use "
        "for implicit task matching."
    )


def rewrite_description(skill_file):
    frontmatter, body = frontmatter_and_body(skill_file)
    name = skill_name(frontmatter, skill_file)
    frontmatter = re.sub(
        r"^description:.*(?:\n(?![A-Za-z0-9_-]+:).*)*",
        "description: " + manual_description(name),
        frontmatter,
        count=1,
        flags=re.M,
    )
    skill_file.write_text(f"---\n{frontmatter}\n---\n{body}")


def rewrite_using_superpowers():
    skill_file = VENDOR_DIR / "skills" / "using-superpowers" / "SKILL.md"
    if not skill_file.exists():
        return
    frontmatter, _ = frontmatter_and_body(skill_file)
    body = """# Using Superpowers Manually

This is a locally customized manual-trigger copy of Superpowers.

## Activation Rule

Only use Superpowers skills when the current user message explicitly does one of these:

- Asks to use Superpowers.
- Names a Superpowers skill, such as `$superpowers:brainstorming`.
- Asks about configuring, maintaining, or explaining Superpowers.

Do not use Superpowers skills because a task merely resembles planning, debugging, TDD, verification, code review, or implementation work.

## Skill Selection

When the user explicitly requests Superpowers for a task, choose the smallest relevant set of Superpowers skills. If the user names one specific skill, load only that skill unless they ask for a broader workflow.

## Instruction Priority

User and project instructions override Superpowers. If a user says not to use Superpowers, do not use it.

## Platform Notes

Use the platform's normal skill invocation mechanism. In Codex, skills may appear as `$superpowers:<skill-name>` or as vendor-provided skills from this local package.
"""
    skill_file.write_text(f"---\n{frontmatter}\n---\n\n{body}")


def apply_manual_rules():
    skill_files = sorted((VENDOR_DIR / "skills").glob("*/SKILL.md"))
    if not skill_files:
        raise RuntimeError(f"no skills found under {VENDOR_DIR / 'skills'}")
    for skill_file in skill_files:
        rewrite_description(skill_file)
    rewrite_using_superpowers()


def write_metadata(commit, updated):
    METADATA_FILE.write_text(
        json.dumps(
            {
                "upstream": UPSTREAM_URL,
                "upstreamCommit": commit,
                "manualTriggerRules": True,
                "updatedAt": dt.datetime.now(dt.timezone.utc).isoformat(),
                "updated": updated,
            },
            indent=2,
            sort_keys=True,
        )
        + "\n"
    )


def main():
    parser = argparse.ArgumentParser(
        description="Update local manual-trigger Superpowers skills from GitHub."
    )
    parser.add_argument("--force", action="store_true", help="refresh even when HEAD is unchanged")
    parser.add_argument("--no-sync", action="store_true", help="skip asm sync after updating")
    args = parser.parse_args()

    latest = latest_upstream_commit()
    current = read_metadata().get("upstreamCommit")
    updated = args.force or latest != current or not VENDOR_DIR.exists()

    if updated:
        print(f"Updating superpowers: {current or 'none'} -> {latest}")
        copy_upstream(latest)
    else:
        print(f"Superpowers already up to date at {latest}")

    apply_manual_rules()
    write_metadata(latest, updated)

    if not args.no_sync:
        print("Running asm sync")
        run(["asm", "sync"], capture=False)

    print("Manual-trigger Superpowers is ready")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception as exc:
        print(f"error: {exc}", file=sys.stderr)
        raise SystemExit(1)
