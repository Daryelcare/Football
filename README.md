# Gunners Memory Test

A floodlit quiz game on Arsenal's real matches from July 2024 onwards, in every competition, built for a laptop.

Open `index.html` in a browser. Everything is in that one file. Progress is saved in the browser.

## Game modes
- **Classic**: choose how many matches (5, 10, 20, 38 or any number). Score, plus bonus points for naming Arsenal's scorers and the date.
- **Time Attack**: 90 seconds, as many scores as possible.
- **Sudden Death**: keep going until a result is called wrong.
- **Who Scored?**: the score is shown, pick an Arsenal scorer from four names.
- **Season Replay**: a whole season in date order.
- **Daily Challenge**: five matches picked by the date.
- **Revenge**: only matches answered wrongly before.

Also: career ranks and XP, 17 badges, streak bonuses, a Hall of Fame for several players, a stats page, an end-of-round report, sounds and keyboard shortcuts (press `?`).

## Updating the results

```
python3 scripts/update_data.py            # 2024-25, 2025-26, 2026-27
```

The script reads Wikipedia's "20xx–yy Arsenal F.C. season" articles and rewrites the data block in `index.html`.
