# Neon Piano
Two Python desktop music games built with Pygame.

## Run
```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python main.py
```
Windows: activate with `.venv\\Scripts\\activate`.

## Free Play
A–L play white keys; Q–P provide sharps where mapped. Multiple simultaneous notes, key highlights, glow, and note labels.

## Piano Tiles
D F J K control four lanes. Tap notes on the hit line; hold purple notes to completion. Score, combo, accuracy, and feedback are displayed. R restarts; Escape returns to the menu.

## Audio and chart
The built-in piano-like synthesizer uses decaying harmonics. The tiles chart is generated in `song` as `(seconds, lane, duration)` tuples. It is a demo chart, not an imported song; add authored charts and matching licensed audio for full song support. Accuracy counts successful notes rather than timing-weighted accuracy. Holding notes are judged on completion or early release. No external audio assets required.

## Tech
Python, Pygame. Tested syntax with Python 3. GitHub project; contributions welcome.
