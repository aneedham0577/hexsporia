# Combat: restored melodic phrasing

The previous accelerated lead contained all its notes, but halving every duration
also produced 32nd-note pickups and compressed phrases against the slower chord
progression. This version restores the approved melody/chord timing, including
the longer-note contrasting section. Sixteenth-note bass and busy percussion
remain. Clean chord voicings and the linear master are retained.

- `combat_preview.ogg`: opening and longer-note sections.
- `combat_full.ogg` / `.wav`: full arrangement.
- `combat.json`: settings and section times.

Regenerate:

```powershell
.venv/Scripts/python.exe python/compose_clear_phase_pair.py --combat-revised
```

Previous combat, build, and Godot files are preserved.
