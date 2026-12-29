# Production review

Before delivery inspect each actual export and the intended thumbnail or mobile preview when available. Keep a finding, correction and retest for material issues. Avoid a made-up quality score.

1. Check exact text, language shaping, spelling, brand names, logos, numbers with units, supporting evidence, source rights and important disclaimers. Never pass a mock asset off as real work.
2. Inspect visual hierarchy, thumbnail legibility, subject integrity, shadows, edges, cropping, unwanted generated words, anatomy, geometry and line breaks. Confirm each depicted step matches its caption. Check the first and final frames of a carousel as well as every middle slide.
3. Verify legibility on the actual image in dark and light regions. Check overlap, padding, margins, crop and profile previews. Use platform-specific overlays when available. Never infer mobile readability from pixel dimensions alone. Write alt text for meaning, not a list of keywords.
4. Check file format, aspect ratio, orientation, dimensions, slide naming/order and distinct variants. Review destinations and scannability of QR codes if present. Use a verified QR asset only. Confirm the actual source exists before claiming editability. If a stated requirement is unmet, correct it where possible and disclose remaining limits.

## Optional read-only checks
Run python3 -B scripts/check.py --brief assets/brief.json to test the synthetic layout example. For real work pass an authorized layout JSON with actual coordinates. Supply selected exports as positional files after --. Use one brief per canvas. With no layout data, omit --brief and inspect files directly. Pillow is needed only for the file check. The tool never opens paths from JSON.

- width and height are canvas pixels. safe is a design inset [left,top,right,bottom] in pixels. Use confirmed values from the brief or mark them provisional. Blocks need unique id and box [x,y,width,height]. Mark edge-to-edge backgrounds decorative true. Intentional overlaps between content blocks still merit visual review.
- Supply fg and bg as solid #RRGGBB pairs only where known, and min_contrast as a chosen design target. The default 4.5 is a conservative internal screening choice. A numeric result cannot certify pixels over photography. Supply intended_copy and observed_copy only for verified text or a reviewed transcription. Never fake coordinates or text inspection.
- The output flags bounds, safe-margin concerns, collisions, supplied text mismatch, low specified contrast, identical file bytes, multi-frame assets and unexpected dimensions. Source file numbers follow argument order. Correct in the original authoring tool or regenerate with image generation. Repeat checks on the new version. Treat missing tests as unverified.
