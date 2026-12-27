# Mainsail Themes

Four themes for [Mainsail](https://github.com/mainsail-crew/mainsail), the Klipper web interface, made to be a starting point for your own. This is a beta.

| Crayon | Neon District |
|---|---|
| ![Crayon](screenshots/crayon.jpg) | ![Neon District](screenshots/neon-district.jpg) |

| Tacticool | Blueprint |
|---|---|
| ![Tacticool](screenshots/tacticool.jpg) | ![Blueprint](screenshots/blueprint.jpg) |

They change how Mainsail looks, not what it does. Your printer config is never touched and Klipper is not restarted.

Tested with Mainsail v2.19.0 in Chrome on simulated printers, not yet on a physical one. The pages were compared with stock Mainsail at two window widths, 1400 and 390 pixels, and at 390 only while idle. Other versions and browsers may show small faults. A recent browser is needed, and Mainsail's dark mode, which is its default.

## Before you use one

Whatever theme you use, keep a way to stop your printer that doesn't depend on a web page.

These are personal projects, made for fun. They are free and provided as is, with no warranty and no guarantee that they work on your setup. You use them at your own risk. JDP3D is not responsible for failed prints, damage or injury.

## Install

You need SSH access to the machine that runs Klipper.

1. Download this repository as a ZIP, copy it to the machine and unpack it.
2. In the unpacked folder, run one of these, without `sudo`:

   ```
   python3 install.py crayon
   python3 install.py neon-district
   python3 install.py tacticool
   python3 install.py blueprint
   ```

3. Reload Mainsail with Ctrl+Shift+R.

If your folders are not `~/printer_data/config` and `~/mainsail`, for example with several printers on one machine, say where they are:

```
python3 install.py crayon --config ~/printer_2_data/config --web ~/mainsail
```

A theme you already have is moved to `.theme-backup` in the config folder, not deleted. Its side menu links are kept.

**Remove it:** `python3 install.py --uninstall` puts back what you had before.

**Switch themes:** open **Theme** in Mainsail's side menu and press Apply on another theme, or on stock Mainsail. Each theme keeps its own settings. Running the install command with another name does the same.

**Update:** download the new version and run the install command again.

**After a Mainsail update** the Theme page may be gone, because the update replaces Mainsail's folder. Run the install command again. The theme itself is not affected.

### Without SSH

In Mainsail, open Machine, show hidden files, and create a folder named `.theme` in the config folder. Upload everything from `shared` and from `themes/<name>` into it. You will not have the Theme page, but you can edit `user.css` instead.

## Make it yours

Open **Theme** in Mainsail's side menu.

![Theme page](screenshots/settings.png)

- **Themes:** switch between the installed themes and stock Mainsail.
- **Colors:** pick them and press Save.
- **Macro groups:** your own groups are listed by name. In Crayon each can have its own color. Half width puts two small groups side by side; drag them next to each other on the dashboard first.
- **Logo:** upload your own, or have none. None is the default.

The page saves to `.theme/user.css`, which is loaded last and kept when you update. You can edit that file by hand too. Put your own CSS below the settings block:

```css
/* Stop the moving background. Tacticool and Blueprint have none. */
:root { --cr-drift: paused; }   /* Crayon */
:root { --nd-pan: paused; }     /* Neon District */
```

The name at the top left is `sidebar-logo.svg`. Replace that file to change it. It is a picture, like the radar in Tacticool or the nozzle in Blueprint (`sidebar-background.svg`), so the colors you pick do not change it. An update or a switch puts the original back, and your version is then in `.theme-backup/<name>-previous`.

The Theme page has no login of its own. Anyone who can open Mainsail on your network can also change the theme and upload a logo, so do not make Mainsail reachable from the internet without a login in front of it. If your Moonraker requires a login, the page cannot save; edit `user.css` by hand instead.

An SVG logo with scripts, animation or links in it is refused. That guards against a bad file you picked by mistake. It is not a lock: someone on your network can still upload files through Moonraker itself.

## Make a new theme

1. Copy a folder in `themes` and give it a new name.
2. In `settings.json`, set `id` to the folder name, and `name` to what people should see. `about` is one line for the Theme page. `colors` lists the CSS variables the Theme page offers.
3. Change `theme.css`. Keep Emergency Stop red and easy to read.
4. If you like, add `preview.jpg`, a picture for the Theme page, 560 pixels wide.
5. Run `python3 install.py <your folder name>`.

Check more than the idle dashboard: a running print, a paused print, the Start Job dialog, and the red error card after an Emergency Stop.

| File | What it is |
|---|---|
| `custom.css` | The file Mainsail loads. It only imports the others. |
| `layout.css`, `fixes.css` | Page structure, shared by the themes. No colors. |
| `theme.css` | The look. |
| `user.css` | Your settings. |
| `settings.json` | What the Theme page offers. |

## License

MIT, see [LICENSE](LICENSE). Use it, change it, share it.

The fonts in Crayon (Fredoka and Nunito), Tacticool (JetBrains Mono) and Blueprint (Barlow Semi Condensed) are under the SIL Open Font License, see `FONTS-OFL.txt` in each theme's folder.

This project is not affiliated with Mainsail or Klipper.
