# Gunners Memory Test

A quiz that picks a random real Arsenal match (2024/25 onwards, every competition) and asks for the score, with bonus points for naming Arsenal's scorers and the exact date.

Open `index.html` in a browser. Everything is in that one file; points and history are saved in the browser.

## Updating the results

```
python3 scripts/update_data.py            # 2024-25, 2025-26, 2026-27
python3 scripts/update_data.py 2026-27    # or pick seasons
```

The script reads Wikipedia's "20xx–yy Arsenal F.C. season" articles (match boxes: date, score, scorers, extra time, penalties, venue) and rewrites the data block in `index.html`.
