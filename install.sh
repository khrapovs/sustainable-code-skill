#!/bin/sh
set -eu

destination="${HOME:?HOME must be set}/.agents/skills/sustainable-code"
replace=false

if [ -e "$destination" ] || [ -L "$destination" ]; then
    printf '%s already exists. Replace it and discard its contents? [y/N] ' "$destination" >&2
    if ! read -r answer </dev/tty; then
        echo "Installation cancelled: confirmation requires a terminal." >&2
        exit 1
    fi
    case "$answer" in
        [yY]|[yY][eE][sS]) replace=true ;;
        *) echo "Installation cancelled." >&2; exit 1 ;;
    esac
fi

temp_dir=$(mktemp -d)
staged_dir=
trap 'rm -rf "$temp_dir"; if [ -n "$staged_dir" ]; then rm -rf "$staged_dir"; fi' EXIT
trap 'exit 1' HUP INT TERM

git clone --depth 1 https://github.com/khrapovs/sustainable-code-skill.git "$temp_dir/repo"
source_dir="$temp_dir/repo/skills/sustainable-code"
if [ ! -f "$source_dir/SKILL.md" ]; then
    echo "Installation failed: skill definition not found in the repository." >&2
    exit 1
fi

mkdir -p "$(dirname "$destination")"
staged_dir=$(mktemp -d "$(dirname "$destination")/.sustainable-code.XXXXXX")
if ! cp -R "$source_dir/." "$staged_dir/"; then
    echo "Installation failed: could not copy the skill to $destination." >&2
    exit 1
fi

if [ "$replace" = true ]; then
    rm -rf "$destination"
elif [ -e "$destination" ] || [ -L "$destination" ]; then
    echo "Installation failed: $destination already exists." >&2
    exit 1
fi
mv "$staged_dir" "$destination"
staged_dir=
echo "Installed sustainable-code to $destination"
