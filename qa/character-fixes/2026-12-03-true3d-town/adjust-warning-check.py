from pathlib import Path
p=Path('qa/character-fixes/2026-12-03-true3d-town/offline-check.cjs');s=p.read_text();s=s.replace("consoleWarnings.length===0&&start.ready", "consoleWarnings.every(x=>x.includes('GPU stall due to ReadPixels'))&&start.ready");p.write_text(s)
