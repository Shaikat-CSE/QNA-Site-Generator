#!/usr/bin/env python3
"""
PRODUCTION Pipeline: Auto-detect and crop diagrams for answers/mark scheme
Uses percentage-based coordinates - TESTED AND WORKING
"""

import requests
import json
import base64
import subprocess
import shutil
from pathlib import Path
from PIL import Image
import re
import os
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Config
KIMI_API_KEY = os.getenv('KIMI_API_KEY')
if not KIMI_API_KEY:
    raise ValueError("KIMI_API_KEY not found in environment. Please create a .env file with your API key.")

KIMI_API_BASE = "https://api.sfkey.cn"
KIMI_MODEL = "kimi-k2.6"
PDF_FILE = "2019-jun-igcse-biology-edexcel-4bi1-1-0-ms.pdf"
HTML_DIR = Path("answers_html_kimi_final")
RESOLUTION = 200

# Mark scheme diagrams (if any - usually mark schemes have fewer diagrams)
DIAGRAM_PAGES = {
    # 1: [4],  # Uncomment if Answer 1 has diagrams
    # 2: [5],  # Uncomment if Answer 2 has diagrams
    # Add more as needed
}

def extract_page_image(pdf_path, page_num):
    """Extract page at consistent resolution"""
    output_name = f"temp_answer_final_p{page_num}"
    generated = f"{output_name}-{page_num:02d}.png"

    pdftoppm = shutil.which("pdftoppm") or "/opt/homebrew/bin/pdftoppm"
    if Path(pdftoppm).exists() or shutil.which("pdftoppm"):
        cmd = [
            pdftoppm, "-png",
            "-f", str(page_num), "-l", str(page_num),
            "-r", str(RESOLUTION), pdf_path, output_name
        ]
        subprocess.run(cmd, check=True, capture_output=True)
        return generated if Path(generated).exists() else None

    import fitz

    doc = fitz.open(pdf_path)
    page = doc.load_page(page_num - 1)
    matrix = fitz.Matrix(RESOLUTION / 72, RESOLUTION / 72)
    pix = page.get_pixmap(matrix=matrix, alpha=False)
    pix.save(generated)
    doc.close()
    return generated if Path(generated).exists() else None

def encode_image(path):
    with open(path, 'rb') as f:
        return base64.b64encode(f.read()).decode('utf-8')

def detect_diagram_bbox(image_path):
    """Detect diagram using percentage-based coordinates"""
    img_b64 = encode_image(image_path)
    img = Image.open(image_path)
    w, h = img.size

    prompt = f"""Analyze mark scheme page ({w}x{h}px). Find the DIAGRAM/ILLUSTRATION.

Return PERCENTAGES (0-100) of image dimensions:
{{"left_pct": <float>, "top_pct": <float>, "right_pct": <float>, "bottom_pct": <float>}}

Include diagram labels. Exclude text answers. ONLY JSON."""

    try:
        response = requests.post(
            f"{KIMI_API_BASE}/v1/chat/completions",
            headers={"Authorization": f"Bearer {KIMI_API_KEY}", "Content-Type": "application/json"},
            json={
                "model": KIMI_MODEL,
                "messages": [{"role": "user", "content": [
                    {"type": "image_url", "image_url": {"url": f"data:image/png;base64,{img_b64}"}},
                    {"type": "text", "text": prompt}
                ]}],
                "temperature": 0.1,
                "max_tokens": 200
            },
            timeout=60
        )
        response.raise_for_status()
        content = response.json()['choices'][0]['message']['content']

        bbox_pct = json.loads(re.search(r'\{[^}]+\}', content).group())
        bbox_px = {
            'left': int(w * bbox_pct['left_pct'] / 100),
            'top': int(h * bbox_pct['top_pct'] / 100),
            'right': int(w * bbox_pct['right_pct'] / 100),
            'bottom': int(h * bbox_pct['bottom_pct'] / 100)
        }
        print(f"      {bbox_pct} → {bbox_px}")
        return bbox_px
    except Exception as e:
        print(f"      ✗ Error: {e}")
        return None

def crop_diagram(image_path, bbox):
    img = Image.open(image_path)
    return img.crop((bbox['left'], bbox['top'], bbox['right'], bbox['bottom']))

def img_to_base64(img):
    from io import BytesIO
    buf = BytesIO()
    img.save(buf, format="PNG")
    return base64.b64encode(buf.getvalue()).decode('utf-8')

def process_answer(answer_num):
    print(f"\n{'='*60}\nAnswer {answer_num}\n{'='*60}")

    html_file = HTML_DIR / f"answer_{answer_num}.html"
    if not html_file.exists():
        print("  ✗ HTML not found")
        return False

    html = html_file.read_text(encoding='utf-8')

    if answer_num not in DIAGRAM_PAGES:
        print("  No diagrams")
        return True

    for idx, page in enumerate(DIAGRAM_PAGES[answer_num], 1):
        print(f"  Diagram {idx} (page {page}):")

        page_img = extract_page_image(PDF_FILE, page)
        if not page_img:
            print("    ✗ Extract failed")
            continue

        bbox = detect_diagram_bbox(page_img)
        if not bbox:
            print("    ✗ Detection failed")
            Path(page_img).unlink(missing_ok=True)
            continue

        try:
            diagram = crop_diagram(page_img, bbox)
            diagram_b64 = img_to_base64(diagram)

            placeholder = f"{{{{DIAGRAM_{answer_num}_{idx}}}}}"
            replacement = f'<div class="diagram-container"><img src="data:image/png;base64,{diagram_b64}" alt="Answer {answer_num} - Diagram {idx}"></div>'

            if placeholder in html:
                html = html.replace(placeholder, replacement)
                print(f"    ✓ Inserted")
            else:
                print(f"    ⚠ Placeholder not found")
        except Exception as e:
            print(f"    ✗ Crop error: {e}")
        finally:
            Path(page_img).unlink(missing_ok=True)

    html_file.write_text(html, encoding='utf-8')
    return True

def main():
    print("PRODUCTION Answer Diagram Pipeline")
    print("="*60)
    print(f"Output: {HTML_DIR}/\n")

    HTML_DIR.mkdir(exist_ok=True)

    # Copy HTML files from kimi folder
    for a in range(1, 6):
        src = Path("answers_html_kimi") / f"answer_{a}.html"
        dst = HTML_DIR / f"answer_{a}.html"
        if src.exists():
            dst.write_text(src.read_text())

    if not DIAGRAM_PAGES:
        print("⚠ No diagrams configured in DIAGRAM_PAGES")
        print("Mark schemes usually have few/no diagrams")
        print("If needed, add diagram pages to DIAGRAM_PAGES dict\n")

    for a in range(1, 6):
        process_answer(a)

    print("\n" + "="*60)
    print(f"✓ Complete! Check {HTML_DIR}/")

if __name__ == "__main__":
    main()
