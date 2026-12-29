"""Read-only checks for declared design geometry, safe-zone presets, and explicit raster files."""
import argparse
import hashlib
import json
import math
import os
import re
import sys
import unicodedata
from itertools import combinations


PRESETS_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'assets', 'presets.json')


def unique_pairs(items):
    obj={}
    for k,v in items:
        if k in obj:
            raise ValueError('Duplicate JSON field: '+k)
        obj[k]=v
    return obj


def no_nonfinite(token):
    raise ValueError('Non-finite JSON constant: '+token)


def load_presets():
    with open(PRESETS_PATH,encoding='utf-8-sig') as f:
        doc=json.load(f,object_pairs_hook=unique_pairs,parse_constant=no_nonfinite)
    presets=doc.get('presets',{})
    if not isinstance(presets,dict) or not presets:
        raise ValueError('Invalid presets file')
    return presets


def numeric(value):
    if type(value) not in (float,int) or not math.isfinite(value):
        raise ValueError('Expected finite numeric geometry')
    return value


def quad(value,label):
    if not isinstance(value,list) or len(value)!=4:
        raise ValueError('Expected 4 numeric values for '+label)
    return tuple(numeric(v) for v in value)


def luminance(color):
    if not isinstance(color,str) or not re.fullmatch('#[a-fA-F0-9]{6}',color):
        raise ValueError('Expected solid #RRGGBB')
    def channel(i):
        c=int(color[i:i+2],16)/255
        return c/12.92 if c<=0.04045 else ((c+0.055)/1.055)**2.4
    return sum(channel(i)*w for i,w in [(1,.2126),(3,.7152),(5,.0722)])


def contrast_ratio(l1,l2):
    lo,hi=sorted((l1,l2))
    return (hi+.05)/(lo+.05)


def inspect_layout(b, preset_name=None, preset=None):
    if not isinstance(b,dict):
        raise ValueError('Brief JSON must be an object')
    w,h=numeric(b['width']),numeric(b['height'])
    left,top,right,bottom=quad(b.get('safe',[0]*4),'safe')
    if min(left,top,right,bottom)<0 or w<=left+right or h<=top+bottom:
        raise ValueError('Invalid canvas or inset')
    flags,boxes,ratios,seen,unknown=[],{},{},set(),[]
    if preset is not None:
        pw,ph=preset['width'],preset['height']
        if (w,h)!=(pw,ph):
            flags.append(['canvas',f'preset_dimension_mismatch:{preset_name}:{pw}x{ph}'])
        elif 'safe' not in b:
            left,top,right,bottom=preset['safe']
    if 'safe' not in b and preset is None: unknown.append('safe_margins')
    blocks=b.get('blocks',[])
    if not isinstance(blocks,list):
        raise ValueError('blocks must be an array')
    if not blocks: unknown.append('block_geometry')
    for block in blocks:
        if not isinstance(block,dict):
            raise ValueError('Each block must be an object')
        name=block['id']
        if not isinstance(name,str) or not name.strip() or name in seen:
            raise ValueError('Invalid or repeated block ID')
        seen.add(name)
        x,y,a,c=quad(block['box'],'box')
        if min(a,c)<=0: raise ValueError('Nonpositive block size')
        decorative=block.get('decorative',False)
        if type(decorative) is not bool:
            raise ValueError('Expected Boolean for decorative')
        if not decorative:
            boxes[name]=(x,y,x+a,y+c)
            if min(x,y)<0 or x+a>w or y+c>h:
                flags.append([name,'outside_canvas'])
            elif x<left or y<top or x+a>w-right or y+c>h-bottom:
                flags.append([name,'outside_brief_inset'])
            if 'fg' in block and 'bg' in block:
                ratio=contrast_ratio(luminance(block['fg']),luminance(block['bg']))
                ratios[name]=round(ratio,2)
                target=numeric(block.get('min_contrast',4.5))
                if not 1<=target<=21: raise ValueError('Invalid contrast target')
                if ratio<target: flags.append([name,'low_specified_contrast'])
            else: unknown.append(name+':contrast')
            if 'intended_copy' in block:
                if not isinstance(block['intended_copy'],str):
                    raise ValueError('Expected text for intended_copy')
                if 'observed_copy' not in block: unknown.append(name+':transcription')
                else:
                    if not isinstance(block['observed_copy'],str):
                        raise ValueError('Expected text for observed_copy')
                    if unicodedata.normalize('NFC',block['intended_copy'])!=unicodedata.normalize('NFC',block['observed_copy']):
                        flags.append([name,'copy_mismatch'])
            elif 'observed_copy' in block and not isinstance(block['observed_copy'],str):
                raise ValueError('Expected text for observed_copy')
    for (a,u),(c,v) in combinations(boxes.items(),2):
        if min(u[2],v[2])>max(u[0],v[0]) and min(u[3],v[3])>max(u[1],v[1]):
            flags.append([a,c,'review_overlap'])
    res=dict(flags=flags,solid_contrast=ratios,untested=unknown)
    if preset_name:
        res['preset']=preset_name
    return res


def _pixel_luminances(img, box):
    x,y,w,h=box
    iw,ih=img.size
    left=max(0,int(math.floor(x)))
    top=max(0,int(math.floor(y)))
    right=min(iw,int(math.ceil(x+w)))
    bottom=min(ih,int(math.ceil(y+h)))
    if right<=left or bottom<=top:
        return []
    crop=img.crop((left,top,right,bottom)).convert('RGB')
    # Downsample very large regions deterministically for speed while keeping distribution intact.
    if crop.width*crop.height>40000:
        crop.thumbnail((200,200))
    lums=[]
    pixels=crop.get_flattened_data() if hasattr(crop,'get_flattened_data') else crop.getdata()
    for r,g,b in pixels:
        def ch(v):
            c=v/255
            return c/12.92 if c<=0.04045 else ((c+0.055)/1.055)**2.4
        lums.append(0.2126*ch(r)+0.7152*ch(g)+0.0722*ch(b))
    lums.sort()
    return lums


def _pct(sorted_vals, p):
    idx=min(len(sorted_vals)-1,max(0,int(round((len(sorted_vals)-1)*p))))
    return sorted_vals[idx]


def inspect_pixel_contrast(img, brief):
    report={}
    flags=[]
    for block in brief.get('blocks',[]):
        if block.get('decorative',False) or 'fg' not in block:
            continue
        name=block['id']
        fg_lum=luminance(block['fg'])
        target=numeric(block.get('min_contrast',4.5))
        lums=_pixel_luminances(img,block['box'])
        if not lums:
            flags.append([name,'empty_pixel_region'])
            continue
        p25,p50,p75=_pct(lums,0.25),_pct(lums,0.5),_pct(lums,0.75)
        c25=round(contrast_ratio(fg_lum,p25),2)
        c50=round(contrast_ratio(fg_lum,p50),2)
        c75=round(contrast_ratio(fg_lum,p75),2)
        report[name]={'p25_contrast':c25,'median_contrast':c50,'p75_contrast':c75,'target':target}
        # Flag when median background luminance fails target (avoids false positives from crisp text strokes).
        if c50<target:
            flags.append([name,'low_pixel_contrast_risk'])
    return {'regions':report,'flags':flags,'note':'Regional background luminance screen only; not OCR or glyph-edge verification.'}


def inspect_files(files, brief, pixel_contrast=False):
    from PIL import Image, ImageOps
    seen={}
    output=[]
    for i,path in enumerate(files,1):
        r={'file':i,'flags':[]}
        try:
            digest=hashlib.sha256()
            with open(path,'rb') as f:
                for part in iter(lambda:f.read(65536),b''): digest.update(part)
            key=digest.hexdigest()
            if key in seen: r['identical_to']=seen[key]
            seen.setdefault(key,i)
            with Image.open(path) as img:
                img.verify()
            with Image.open(path) as img:
                img.load()
                oriented=ImageOps.exif_transpose(img)
                w,h=oriented.size
                r.update(width=w,height=h,format=img.format)
                if getattr(img,'n_frames',1)>1:r['flags'].append('review_all_frames')
                if brief is not None and (w,h)!=(brief['width'],brief['height']):
                    r['flags'].append('dimension_mismatch')
                elif pixel_contrast and brief is not None:
                    pc=inspect_pixel_contrast(oriented,brief)
                    r['pixel_contrast']=pc
                    r['flags'].extend(f[1]+':'+f[0] for f in pc['flags'])
        except (OSError,SyntaxError,EOFError,ValueError,Image.DecompressionBombError):
            r['flags'].append('unreadable_or_unsupported')
        output.append(r)
    return output


UI_ZONES = {
    "instagram-reel": [
        ("top_ui", [0, 0, 1080, 220]),
        ("right_actions", [940, 960, 140, 620]),
        ("bottom_caption", [0, 1520, 1080, 400]),
    ],
    "instagram-story": [
        ("top_profile", [0, 0, 1080, 230]),
        ("bottom_reply", [0, 1600, 1080, 320]),
    ],
    "youtube-thumbnail": [
        ("duration_badge", [1090, 625, 170, 75]),
    ],
    "pinterest-pin": [
        ("bottom_link_bar", [0, 1380, 1000, 120]),
    ],
}


def draw_overlay(image_path, brief, layout_res, out_path, preset_name=None):
    from PIL import Image, ImageDraw, ImageOps
    with Image.open(image_path) as raw:
        base = ImageOps.exif_transpose(raw).convert("RGBA")
    w, h = base.size
    overlay = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)

    # 1. Draw safe-zone margins
    safe = brief.get("safe") if brief else None
    if safe and len(safe) == 4:
        left, top, right, bottom = map(int, safe)
        # Shade outer unsafe margin lightly
        tint = (230, 140, 40, 48)
        draw.rectangle([0, 0, w, top], fill=tint)
        draw.rectangle([0, h - bottom, w, h], fill=tint)
        draw.rectangle([0, top, left, h - bottom], fill=tint)
        draw.rectangle([w - right, top, w, h - bottom], fill=tint)
        draw.rectangle([left, top, w - right, h - bottom], outline=(24, 150, 90, 230), width=3)

    # 2. Draw provisional platform UI overlay zones if preset matches
    for zname, (zx, zy, zw, zh) in UI_ZONES.get(preset_name or "", []):
        draw.rectangle([zx, zy, zx + zw, zy + zh], fill=(210, 45, 45, 58), outline=(210, 45, 45, 210), width=2)
        draw.text((zx + 10, zy + 10), f"UI: {zname}", fill=(255, 255, 255, 240))

    # 3. Draw declared content blocks (green = clean, red = flagged)
    flagged_ids = set()
    if layout_res:
        for fl in layout_res.get("flags", []):
            for item in fl[:-1]:
                flagged_ids.add(item)
    for block in (brief or {}).get("blocks", []):
        if block.get("decorative", False):
            continue
        bid = block["id"]
        x, y, bw, bh = map(int, block["box"])
        is_bad = bid in flagged_ids
        edge = (220, 38, 38, 240) if is_bad else (22, 163, 74, 220)
        fill = (220, 38, 38, 36) if is_bad else (22, 163, 74, 24)
        draw.rectangle([x, y, x + bw, y + bh], fill=fill, outline=edge, width=3)
        tag = f"{bid}{' [FLAG]' if is_bad else ' [OK]'}"
        tw = max(72, len(tag) * 7 + 12)
        draw.rectangle([x, max(0, y - 22), x + tw, max(20, y)], fill=edge)
        draw.text((x + 6, max(2, y - 19)), tag, fill=(255, 255, 255, 255))

    combined = Image.alpha_composite(base, overlay).convert("RGB")
    os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
    combined.save(out_path, format="PNG")
    return os.path.abspath(out_path)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--brief',help='Layout brief JSON path')
    parser.add_argument('--preset',help='Platform preset name from assets/presets.json')
    parser.add_argument('--list-presets',action='store_true',help='Print available platform presets and exit')
    parser.add_argument('--pixel-contrast',action='store_true',help='Screen actual image region luminance against block fg colors (requires --brief)')
    parser.add_argument('--overlay-out',help='Write visual safe-zone + block QA overlay PNG for the first image file')
    parser.add_argument('files',nargs='*')
    args=parser.parse_args()
    try:
        if args.list_presets:
            print(json.dumps(load_presets(),indent=2,ensure_ascii=False))
            sys.exit(0)
        if not args.brief and not args.files and not args.preset:
            parser.error('Supply a brief, preset, or selected files')
        if args.pixel_contrast and (not args.brief or not args.files):
            parser.error('--pixel-contrast requires both --brief and at least one image file')
        if args.overlay_out and not args.files:
            parser.error('--overlay-out requires at least one image file')
        preset_obj=None
        if args.preset:
            presets=load_presets()
            if args.preset not in presets:
                raise ValueError('Unknown preset: '+args.preset)
            preset_obj=presets[args.preset]
        data=None
        result={'manual_review':['mobile_render','brand_and_rights','actual_artwork','live_crop']}
        if args.brief:
            with open(args.brief,encoding='utf-8-sig') as f:
                data=json.load(f,object_pairs_hook=unique_pairs,parse_constant=no_nonfinite)
            result['layout']=inspect_layout(data,args.preset,preset_obj)
        elif preset_obj is not None:
            data={'width':preset_obj['width'],'height':preset_obj['height'],'safe':preset_obj['safe'],'blocks':[]}
            result['preset']={'name':args.preset,**preset_obj,'provisional':True}
        if args.files:
            result['files']=inspect_files(args.files,data,args.pixel_contrast)
        if args.overlay_out:
            result['overlay_written']=draw_overlay(args.files[0],data,result.get('layout'),args.overlay_out,args.preset)
        print(json.dumps(result,indent=2,ensure_ascii=False))
    except (OSError,ValueError,TypeError,KeyError,ImportError,AttributeError,OverflowError) as exc:
        sys.exit('Review input or dependency: '+str(exc))
