# Default apps

Choose which apps open your links, pictures, videos, music and other files in [Serpantinum](https://github.com/ilyamiro/serpantinum).

![Default apps](preview.png)

- One click sets a whole group. Choose an app for pictures and it opens png, webp, avif and every other kind it can.
- Shows which kinds of files still open in another app, and fixes them all at once.
- Search all file types and set a single one, such as `webp` or `magnet`.
- Undo.

## Install

```sh
serpantinum plugin install serpantinum.default-apps
```

Then open **Settings → General**. It needs a Serpantinum with [settings cards](https://serpantinum.dev/docs/plugins/settings-cards), which are newer than 2.8.1, and `python3`.

## What it changes

Your choices are saved in `~/.config/mimeapps.list`, the file every desktop and `xdg-open` use, so they stay when you switch compositors or remove the plugin. Only the lines for the types you set are changed. If a file for one desktop, such as `hyprland-mimeapps.list`, sets the same type, that line is changed too.

Before the first change the file is copied to `~/.local/share/serpantinum/plugin-data/serpantinum.default-apps/mimeapps.list`. Copy it back to undo everything.

If the file is read-only, as with Home Manager, nothing is changed and the plugin shows the lines to add to your configuration.

It uses the permission to run programs for its own Python script, and sends nothing anywhere.
