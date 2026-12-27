# Linux Scripts

## Finding a window
There are times where you want to find the `app_id`, `title` or other attributes of running programs to write Niri window rules (`~/.config/niri/config.kdl`) or to tell notifications apart.

```
# attributes of the currently focused window
niri msg focused-window

# every open window; filter with jq to test the app_id you plan to match
niri msg -j windows | jq '.[] | {app_id, title, workspace_id}'
```

`xprop` still works, but only for XWayland windows.

## Freeing up pacman yay or paru

```
paru -Scc
sudo pacman -Scc
```
