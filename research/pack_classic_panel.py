"""Pack native-resolution panel and control sprites into REAPER-sized textures."""
import hashlib
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).parent / 'libs'))
from PIL import Image, ImageChops

shot, output, stem = sys.argv[1:]
meta = Path(shot).with_suffix('.json')
layout = json.loads(meta.read_text(encoding='utf-8-sig'))
scale = 4
w, h = layout['w'] * scale, layout['h'] * scale
sheet = Image.open(shot).convert('RGB')
assert sheet.width >= 18*w and sheet.height >= h, sheet.size
frames = [sheet.crop((i*w, 0, (i+1)*w, h)) for i in range(18)]
bare = Path(shot).with_name(stem+'-bare.png')
clean = Image.open(bare).convert('RGB') if any(c['kind']=='fader' for c in layout['controls']) else sheet
empty = clean.crop((0,0,w,h))
pages = []
cache = {}
px = py = row = 0

def pack(img):
    global px, py, row
    img = img.convert('RGBA')
    key = (img.size, hashlib.sha256(img.tobytes()).digest())
    if key in cache:
        return cache[key]
    if px + img.width > 2048:
        px, py, row = 0, py + row + 2, 0
    if not pages or py + img.height > 2048:
        pages.append(Image.new('RGBA', (2048, 2048)))
        px = py = row = 0
    pages[-1].paste(img, (px, py))
    ref = [len(pages), px, py, img.width, img.height]
    cache[key] = ref
    px += img.width + 2
    row = max(row, img.height)
    return ref

layout['base'] = [pack(empty.crop((0, y, w, min(y+1536, h)))) for y in range(0,h,1536)]
for control in layout['controls']:
    x,y,cw,ch = [v*scale for v in control.get('art',control['box'])]
    box = (x,y,x+cw,y+ch)
    if control['kind'] == 'fader':
        pad = 14*scale
        box = (max(0,x-pad),max(0,y-pad),min(w,x+cw+pad),min(h,y+ch+pad))
        caps = []
        for frame in (0,8,16):
            at = frames[frame].crop(box)
            track = clean.crop((frame*w+box[0],box[1],frame*w+box[2],box[3]))
            diff = ImageChops.difference(track, at)
            bounds = diff.getbbox()
            assert bounds, (stem, control['name'])
            caps.append(bounds)
            if frame == 8:
                standalone = Image.open(Path(shot).with_name(stem+'-caps.png')).convert('RGBA')
                isolated = standalone.crop((frame*w+box[0],box[1],frame*w+box[2],box[3]))
                bounds = isolated.getchannel('A').getbbox()
                assert bounds and bounds[3]-bounds[1]<ch/2, (stem, bounds)
                caps[-1] = bounds
                cap = isolated.crop(bounds)
                control['cap'] = pack(cap)
        # Sample the entire cap at mid-throw, including its contact shadow.
        # At the extremes the physical cap can overhang the printed track.
        upper = caps[2][3] - cap.height
        travel = (caps[0][1] - upper) / scale
        assert travel > ch / scale * .4, (stem, caps)
        control['motion'] = [(caps[1][0]+box[0]-x)/scale,(caps[0][1]+box[1]-y)/scale,(upper+box[1]-y)/scale]
    else:
        control['frames'] = [pack(frame.crop(box)) for frame in frames[:17]]
for i,page in enumerate(pages,1):
    page.crop((0,0,2048,page.getbbox()[3])).save(Path(output)/f'{stem}-hd{i}.png')
meta.write_text(json.dumps(layout),encoding='utf-8')
