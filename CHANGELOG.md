# Changelog

## Unreleased — dark theme
- **Dark theme (dark gray).** Settings → Look & extras → Theme: Light / Dark, or `"look": { "theme": "dark" }` in
  opensky.json. It switches live, no restart. Event, list and accent colors follow it (tinted dark gray instead of
  pale). The theme is `css/opensky-dark.css`, generated from the light theme by `tools/make-dark-theme.py`, so module
  CSS stays as it is; re-run the script after changing any module's CSS (`tools/test-config.js` checks it's current).
- **Effects: Full / Reduced (faster).** Settings → Look & extras → Effects, or `"look": { "effects": "reduced" }`.
  Reduced drops the blur behind pop-ups and around slideshow photos, which a Pi 4 can't redraw smoothly: menus lag.
- Existing installs: run `./install.sh` again (or `tools/link-mm.sh`) once, so MagicMirror gets the new stylesheet.

## 1.1.0 — 2026-12-01
- **Add photos to the slideshow from your phone** (#22, thanks @chelming): in phone setup → Photos, tap *Add photos
  from this phone* and pick one or many (JPEG, PNG or WebP, up to 40 MB each). Tap a photo there to delete it; it asks
  first. Only a paired phone can do this, nothing is ever overwritten, and it stops before the Pi's storage fills up.
  Added and deleted photos count from the slideshow's next picture on.

## 1.0.5 — 2026-12-01
- **Busy days on Home show what's still to come.** A day with more events than fit used to show its first ones, even
  when they were over. Finished events now only fill the places left, and Home catches up within a minute when one
  ends. (#6)
- Month view: the badge on a full day says "+4 more" instead of just "4" (#8, thanks @chelming), and the events it
  counts no longer show through in a half-cut extra row.
- Phone setup shows the Home Assistant address as you type it and after saving (#18, thanks @chelming). The token
  stays hidden, and so does an address that has a login or a key in it.
- The screen says "Tap Finish", like the phone's button (#9), and an empty Lists page points to phone setup instead of
  a settings file (#16). Thanks @chelming.
- Google Calendar setup: clearer steps, with the Branding page Google asks for before publishing (#11, thanks
  @chelming).
- A password or key changed twice in quick succession could leave the older one in use; the newest is now always used.

## 1.0.4 — 2026-10-27
- **Phone setup: any color for a calendar or a list** — besides the palette chips, the phone's color picker or a
  typed color code (like #8cbfc4), the same as for the accent color.
- A list's Add / Edit popup uses the list's color code too (it stayed blue).

## 1.0.3 — 2026-10-27
- **Calendar and list colors can be color codes too**, like `"color": "#8cbfc4"` (or `#8cf`, any case) — for a
  calendar, a keyword rule or a list. Events get a solid bar in that color on a pale background of it, on Home and in
  the month view. Before, only palette names worked there and a code fell back to an automatic color. Reported by a user.

## 1.0.2 — 2026-10-25
- **Accent color: any color, not just the palette.** Type a color code (#rrggbb or #rgb) in Settings on the screen
  (with a live preview), or pick any color with the phone's color picker in phone setup. A color too light for the
  white button text gets a warning. Codes are checked when saved and when read back; `look.accent` in opensky.json
  accepts them too.
- American spelling throughout: "color".

## 1.0.1 — 2026-10-24
- **Touchscreens: a popup's Add / Save button works when tapped.** On touchscreens that act like a mouse, pressing it
  took the focus off the text box, so the on-screen keyboard closed and the popup slid down under the finger before it
  was lifted — the tap was lost and the popup closed (Return worked). Reported by a user.
- A popup only closes on a tap outside it when the press also started outside it.

## 1.0.0 — 2026-10-23
The first public version: a friendly family wall calendar for a Raspberry Pi touchscreen, built on MagicMirror².

**On the screen**
- **Home**: the week ahead with everyone's events in their colors, daily weather, trash/recycling/yard-waste icons,
  your lists (check off with Undo) and a photo slideshow.
- **Calendar**: month view; tap a day or event to see, add, edit or delete events.
- **Lists**: every list side by side. **Timer**: kitchen timers with a chime. **Word game**: a daily family puzzle
  (the New York Times' daily word by default, OpenSky's own words as backup or by choice).
- **Your own web pages as pages** (Home Assistant dashboards, cameras, school portals…): add them from Settings or
  the phone with a name, an address and an icon; optionally locked with a PIN.
- **Add-on — Music** (`opensky addon music`): the screen becomes an AirPlay and a Spotify Connect speaker, and a Music
  page shows what's playing (cover, song, progress) with previous / play-pause / next and the volume. The same page is
  a **remote for your other speakers** (Sonos, HomePod, Echo, Google…) through Home Assistant. See docs/music.md.
- Header: family name, clock, weather, countdown to the next holiday or birthday, your team's game day.
- **Settings on the screen**: brightness (backlight, monitor over HDMI or picture dimming), evening dim, sleep at
  night, how Sleep turns your screen off (with a Test button and wake on touch), volume, pages, accent color,
  backups, update / restart / shut down.
- On-screen keyboard; returns to Home after a few quiet minutes (touches inside web pages count, too).
- Fits any screen: the layout scales to 720p, 768p, 1080p or 4K screens (`look.scale` to adjust).
- A small notice on Home when a calendar keeps failing (wrong link, expired password), with where to fix it.

**Connects to**
- Calendars: on the screen (no account), any calendar link (Google, Outlook, iCloud, school…), iCloud / Fastmail /
  Nextcloud with editing (CalDAV), Google Calendar with editing, public holidays for about 200 countries.
- Lists: on the screen (no account), Todoist, Home Assistant to-do lists.
- Photos: a folder, a USB stick, or Immich. Weather: Open-Meteo (no key) or OpenWeatherMap.
- Trash days: your pickup day, city presets, or your city's pickup calendar link.

**Setting up and keeping it running**
- One-command installer for Raspberry Pi OS; starts by itself at power-on.
- **Set up from your phone**: scan a QR code, type the code from the screen, add calendars, lists and photos. The
  installer keeps the Pi's Wi-Fi awake so your phone can always reach it.
- Backups: download / restore from the phone, and automatic nightly backups to a USB stick or network folder.
- Updates install the newest **release** (testers can follow `main`); a version that doesn't start is rolled back by
  itself; `opensky rollback`, `opensky backup`.
- Passwords and keys stay in one private file on the Pi; they never reach the screen, the network or the logs.
