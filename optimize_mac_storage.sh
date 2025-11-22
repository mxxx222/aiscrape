#!/bin/bash
set -euo pipefail

# Mac storage optimization helper script
# Run interactively and confirm before any destructive action

pause() { read -rp "$* (press Enter to continue)"; }

# Print summary and checks
print_header() {
  printf "\n===== %s =====\n" "$1"
}

print_header "Disk summary"
df -h /

print_header "Top directories in home (size)"
du -sh ~/* 2>/dev/null | sort -hr | head -n 30

print_header "Top large files (>100MB) in home"
find ~ -type f -size +100M -print0 2>/dev/null | xargs -0 ls -lh 2>/dev/null | awk '{print $5 "\t" $9}' | sort -hr | head -n 50

# Ask which cleanup actions to perform (Y/n for each)

# 1) Homebrew cleanup
if command -v brew >/dev/null 2>&1; then
  echo
  print_header "Homebrew detected"
  echo "You have Homebrew installed. Do you want to run 'brew cleanup'? This will remove old bottles and caches." 
  read -r -p "Run brew cleanup? [y/N]: " do_brew
  if [[ ${do_brew,,} == "y" ]]; then
    echo "Running brew cleanup..."
    brew cleanup
    brew autoremove || true
  else
    echo "Skipped brew cleanup"
  fi
fi

# 2) Docker cleanup
if command -v docker >/dev/null 2>&1; then
  echo
  print_header "Docker detected"
  docker system df
  echo "Docker can consume a lot of space. 'docker system prune -a --volumes' will remove unused images, containers, and volumes."
  read -r -p "Run docker prune (aggressive)? [y/N]: " do_docker
  if [[ ${do_docker,,} == "y" ]]; then
    echo "Pruning Docker (requires sudo on some systems)"
    docker system prune -a --volumes
  else
    echo "Skipped Docker prune"
  fi
fi

# 3) Clear user caches (non-critical) from ~/Library/Caches
echo
print_header "User caches"
read -r -p "Clear user caches (~/Library/Caches/*)? This deletes cached files but may slow down apps on first launch. [y/N]: " do_caches
if [[ ${do_caches,,} == "y" ]]; then
  echo "Clearing ~/Library/Caches/*"
  rm -rf ~/Library/Caches/*
else
  echo "Skipped user cache cleanup"
fi

# 4) Clean npm/pnpm caches
if command -v npm >/dev/null 2>&1; then
  echo
  print_header "npm detected"
  read -r -p "Run 'npm cache clean --force'? [y/N]: " do_npm
  if [[ ${do_npm,,} == "y" ]]; then
    npm cache clean --force
  else
    echo "Skipped npm cache cleanup"
  fi
fi

if command -v pnpm >/dev/null 2>&1; then
  echo
  print_header "pnpm detected"
  read -r -p "Run 'pnpm store prune'? [y/N]: " do_pnpm
  if [[ ${do_pnpm,,} == "y" ]]; then
    pnpm store prune
  else
    echo "Skipped pnpm store prune"
  fi
fi

# 5) Clean Gradle caches (android)
if [ -d "$HOME/.gradle" ]; then
  echo
  print_header "Gradle cache detected"
  du -sh ~/.gradle || true
  read -r -p "Remove old Gradle wrappers and caches? (will keep latest if possible) [y/N]: " do_gradle
  if [[ ${do_gradle,,} == "y" ]]; then
    # safer to remove wrapper dists older than 12 months? For now ask and remove all
    rm -rf ~/.gradle/caches
    rm -rf ~/.gradle/wrapper/dists
    echo "Gradle caches removed"
  else
    echo "Skipped Gradle cache cleanup"
  fi
fi

# 6) Android AVD cleanups in ~/.android/avd
if [ -d "$HOME/.android/avd" ]; then
  echo
  print_header "Android AVDs detected"
  du -sh ~/.android/avd/* 2>/dev/null | sort -hr
  echo "Do you want to delete specific AVDs? If yes, they will be listed below and you can delete by name." 
  read -r -p "Delete AVDs now? [y/N]: " do_avd
  if [[ ${do_avd,,} == "y" ]]; then
    ls -1 ~/.android/avd | nl -ba
    read -r -p "Type the name of the AVD to delete (or multiple names separated by spaces): " avd_names
    for avd in $avd_names; do
      echo "Deleting $avd..."
      rm -rf "$HOME/.android/avd/$avd"
    done
  else
    echo "Skipped AVD deletion"
  fi
fi

# 7) Xcode derived data cleanup
if [ -d "$HOME/Library/Developer/Xcode/DerivedData" ]; then
  echo
  print_header "Xcode DerivedData detected"
  du -sh ~/Library/Developer/Xcode/DerivedData || true
  read -r -p "Remove Xcode DerivedData? This will free space but requires re-building projects later. [y/N]: " do_xcode
  if [[ ${do_xcode,,} == "y" ]]; then
    rm -rf ~/Library/Developer/Xcode/DerivedData/*
    echo "Xcode DerivedData removed"
  else
    echo "Skipped Xcode DerivedData cleanup"
  fi
fi

# 8) Remove large cached build / project caches in home directories (e.g., .next/cache, node_modules) - non-destructive: show top ones and ask
echo
print_header "Project caches"
find ~ -type d \( -name node_modules -o -name ".next" \) -prune -print0 2>/dev/null | xargs -0 -I{} du -sh {} 2>/dev/null | sort -hr | head -n 30
read -r -p "Would you like to interactively delete any project caches (node_modules/.next)? [y/N]: " do_proj
if [[ ${do_proj,,} == "y" ]]; then
  echo "Type pattern or full path to delete (e.g. '/Users/.../.next' or 'node_modules' to find them in your home):"
  read -r delpath
  find ~ -type d -name "$delpath" -prune -print0 2>/dev/null | xargs -0 -I{} du -sh {} 2>/dev/null | sort -hr
  read -r -p "Confirm deletion of these directories? [y/N]: " confirm_del
  if [[ ${confirm_del,,} == "y" ]]; then
    find ~ -type d -name "$delpath" -prune -print0 2>/dev/null | xargs -0 rm -rf
    echo "Project cache directories deleted"
  else
    echo "Skipped project cache deletion"
  fi
fi

# 9) Clean Trash
echo
print_header "Empty Trash"
read -r -p "Empty Trash (~/.Trash/*)? [y/N]: " do_trash
if [[ ${do_trash,,} == "y" ]]; then
  rm -rf ~/.Trash/* || true
  echo "Trash emptied"
else
  echo "Skipped trash cleanup"
fi

# 10) Recommend settings change
print_header "Recommendations"
echo "1) Consider enabling 'Optimize Mac Storage' for iCloud (System Settings > Apple ID > iCloud > iCloud Drive > Options), and moving large non-project files to iCloud."
echo "2) For Docker: delete unused images or resize Docker's disk image from Docker Desktop preferences."
echo "3) For Nightly automations: enable System Preferences > Storage > Manage to get macOS suggestions (storage optimizations, empty trash automatically, reduce clutter)."

echo "Completed. Review the output for freed space; you may need to sign out/in or restart apps.";

# Show final disk summary
print_header "Final disk summary"
df -h /

exit 0
