#!/bin/sh
set -eu

destination="${HOME:?HOME must be set}/.agents/skills/sustainable-code"

if [ -e "$destination" ] || [ -L "$destination" ]; then
    echo "Installation failed: $destination already exists; remove it before reinstalling." >&2
    exit 1
fi

temp_dir=$(mktemp -d)
trap 'rm -rf "$temp_dir"' EXIT HUP INT TERM

git clone --depth 1 https://github.com/khrapovs/sustainable-code-skill.git "$temp_dir/repo"
source_dir="$temp_dir/repo/skills/sustainable-code"
if [ ! -f "$source_dir/SKILL.md" ]; then
    echo "Installation failed: skill definition not found in the repository." >&2
    exit 1
fi

mkdir -p "$(dirname "$destination")"
mkdir "$destination"
if ! cp -R "$source_dir/." "$destination/"; then
    echo "Installation failed: could not copy the skill to $destination." >&2
    exit 1
fi

echo "Installed sustainable-code to $destination"
