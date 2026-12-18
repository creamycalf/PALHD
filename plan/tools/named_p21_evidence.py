"""Cross-check original dialogue labels and preview existing walking frames."""
import json
import struct
from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[2]
EVIDENCE = ROOT / 'plan/inventory/立绘人物'
OUT = EVIDENCE / 'P21'
OUT.mkdir(exist_ok=True)


def read(path):
    return json.loads(path.read_text(encoding='utf-8'))


archive = (ROOT / 'resources/pal98-runtime/sss.mkf').read_bytes()
messages = (ROOT / 'resources/pal98-runtime/m.msg').read_bytes()


def chunk(index):
    start, end = struct.unpack_from('<II', archive, index * 4)
    return archive[start:end]


offsets = chunk(3)
code = list(struct.iter_unpack('<4H', chunk(4)))
inventory = read(EVIDENCE / 'P20/C1-deferred-event-audit.json')
for unit in inventory['units']:
    for links in unit.get('originalEventLinks', {}).values():
        for link in links:
            index = link['portraitScript'] + 1
            opcode, message, _, _ = code[index]
            if opcode == 0xFFFF and message * 4 + 8 <= len(offsets):
                start, end = struct.unpack_from('<II', offsets, message * 4)
                label = messages[start:end].decode('gb18030', errors='replace').strip()
                if label.endswith(('：', ':')):
                    link.update(speakerLabel=label[:-1], speakerScript=index)
            link['portraitAtEventEntry'] = link['scriptEntry'] == link['portraitScript']
    if 'originalEventLinks' in unit:
        unit['mgoIdentityConfirmed'] = False
        unit['status'] = '已核对立绘指令后一条说话人标签。事件主体仍需结合场景或动作核实。'
(OUT / 'C1-dialogue-crosscheck.json').write_text(
    json.dumps(inventory, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')

for number in (99, 526):
    group = EVIDENCE / f'P20/mgo{number}-v2-baseline'
    preview = Image.new('RGBA', (1000, 960), (64, 67, 69, 255))
    draw = ImageDraw.Draw(preview)
    for index in range(12):
        path = group / f'frame{index:02d}.png'
        frame = Image.open(path).convert('RGBA')
        frame = frame.crop(frame.getchannel('A').point(lambda a: 255 if a > 96 else 0).getbbox())
        frame.thumbnail((280, 209), Image.Resampling.LANCZOS)
        row, column = divmod(index, 3)
        preview.alpha_composite(frame, (column * 330 + (330 - frame.width) // 2,
                                       row * 240 + 225 - frame.height))
        draw.text((column * 330 + 18, row * 240 + 10), str(index), fill='white')
    preview.convert('RGB').save(OUT / f'mgo{number}-v2-gait.jpg', quality=94)
