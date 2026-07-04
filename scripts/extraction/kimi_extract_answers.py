#!/usr/bin/env python3
"""
Extract answer/mark scheme pages and convert to HTML with placeholders
Same approach as questions but for the mark scheme PDF
"""

import subprocess
import shutil
import json
from pathlib import Path
import base64
import requests
import re
import os
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Kimi API configuration
KIMI_API_KEY = os.getenv('KIMI_API_KEY')
if not KIMI_API_KEY:
    raise ValueError("KIMI_API_KEY not found in environment. Please create a .env file with your API key.")

KIMI_API_BASE = "https://api.sfkey.cn"
KIMI_MODEL = "kimi-k2.6"

PDF_FILE = "2019-jun-igcse-biology-edexcel-4bi1-1-0-ms.pdf"
OUTPUT_DIR = Path("answers_html_kimi")

# Mark scheme structure (verified from PDF):
# Page 1-3: Cover and general guidance
# Page 4: Question 1 answers
# Page 5-6: Question 2 answers
# Page 7-8: Question 3 answers
# Page 9: Question 4 answers
# Page 10-11: Question 5 answers
ANSWER_RANGES = {
    1: (4, 4),    # Answer 1: page 4
    2: (5, 6),    # Answer 2: pages 5-6
    3: (7, 8),    # Answer 3: pages 7-8
    4: (9, 9),    # Answer 4: page 9
    5: (10, 11),  # Answer 5: pages 10-11
}

def extract_page_as_image(pdf_path, page_num, resolution=150):
    """Extract PDF page as PNG"""
    output_name = f"temp_answer_page_{page_num}"
    generated_file = f"{output_name}-{page_num:02d}.png"

    pdftoppm = shutil.which("pdftoppm") or "/opt/homebrew/bin/pdftoppm"
    if Path(pdftoppm).exists() or shutil.which("pdftoppm"):
        cmd = [
            pdftoppm,
            "-png",
            "-f", str(page_num),
            "-l", str(page_num),
            "-r", str(resolution),
            pdf_path,
            output_name
        ]

        subprocess.run(cmd, check=True)
        return generated_file if Path(generated_file).exists() else None

    import fitz

    doc = fitz.open(pdf_path)
    page = doc.load_page(page_num - 1)
    matrix = fitz.Matrix(resolution / 72, resolution / 72)
    pix = page.get_pixmap(matrix=matrix, alpha=False)
    pix.save(generated_file)
    doc.close()
    return generated_file if Path(generated_file).exists() else None

def encode_image_to_base64(image_path):
    """Encode image to base64"""
    with open(image_path, 'rb') as f:
        return base64.b64encode(f.read()).decode('utf-8')

def call_kimi_api(prompt, image_paths):
    """Call Kimi API with images"""
    url = f"{KIMI_API_BASE}/v1/chat/completions"

    headers = {
        "Authorization": f"Bearer {KIMI_API_KEY}",
        "Content-Type": "application/json"
    }

    content = []

    # Add all images
    for img_path in image_paths:
        img_b64 = encode_image_to_base64(img_path)
        content.append({
            "type": "image_url",
            "image_url": {
                "url": f"data:image/png;base64,{img_b64}"
            }
        })

    # Add prompt
    content.append({
        "type": "text",
        "text": prompt
    })

    payload = {
        "model": KIMI_MODEL,
        "messages": [{"role": "user", "content": content}],
        "temperature": 0.3,
        "max_tokens": 8000
    }

    try:
        response = requests.post(url, headers=headers, json=payload, timeout=120)
        response.raise_for_status()
        return response.json()
    except Exception as e:
        print(f"Error: {e}")
        return None

def generate_html_for_answer(answer_num, start_page, end_page):
    """Generate HTML for an answer using Kimi API"""

    print(f"\nProcessing Answer {answer_num} (pages {start_page}-{end_page})...")

    # Use lower resolution for multi-page answers
    num_pages = end_page - start_page + 1
    resolution = 100 if num_pages >= 3 else 150

    # Extract all pages as images
    page_images = []
    for page in range(start_page, end_page + 1):
        img_path = extract_page_as_image(PDF_FILE, page, resolution)
        if img_path:
            page_images.append(img_path)

    print(f"  ✓ Extracted {len(page_images)} page(s) at {resolution}dpi")

    # Prompt for Kimi
    prompt = f"""You are analyzing pages {start_page}-{end_page} of an IGCSE Biology MARK SCHEME / ANSWER KEY (Question {answer_num}).

IMPORTANT INSTRUCTIONS:
1. Extract ALL answer content and convert it to clean, semantic HTML
2. Identify diagrams/images if any and provide placeholder {{{{DIAGRAM_{answer_num}_X}}}}
3. Preserve mark allocations like [1], [2], [3]
4. Preserve marking guidance, acceptable answers, and mark schemes
5. Use proper HTML structure

Return ONLY valid HTML code for the answer content (no <!DOCTYPE>, <html>, <head>, or <body> tags).
Use this structure:

<div class="answer-number">Answer {answer_num}</div>
<div class="marking-points">
  <div class="mark-point">
    <span class="point-text">[Acceptable answer]</span>
    <span class="marks">[1]</span>
  </div>
</div>

Do NOT include any explanations - return ONLY the HTML code."""

    response = call_kimi_api(prompt, page_images)

    if not response or 'choices' not in response:
        print(f"  ✗ Failed to get response from Kimi")
        return None

    html_content = response['choices'][0]['message']['content']

    # Remove markdown code blocks if present
    if '```html' in html_content:
        html_content = html_content.split('```html')[1].split('```')[0]
    elif '```' in html_content:
        html_content = html_content.split('```')[1].split('```')[0]

    html_content = html_content.strip()

    print(f"  ✓ Generated HTML ({response.get('usage', {}).get('total_tokens', '?')} tokens)")

    # Clean up temp files
    for img_path in page_images:
        Path(img_path).unlink()

    return html_content

def wrap_in_template(answer_html, answer_num):
    """Wrap answer HTML in full page template"""

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>IGCSE Biology Answer {answer_num}</title>
    <style>
        * {{
            margin: 0;
            padding: 0;
            box-sizing: border-box;
        }}

        body {{
            font-family: 'Arial', sans-serif;
            background-color: #f5f5f5;
            padding: 20px;
            line-height: 1.6;
        }}

        .answer-paper {{
            max-width: 900px;
            margin: 0 auto;
            background-color: white;
            border: 2px solid #2a7d2e;
            border-radius: 8px;
            padding: 40px;
            box-shadow: 0 4px 6px rgba(0, 0, 0, 0.1);
        }}

        .header {{
            text-align: center;
            font-weight: bold;
            font-size: 18px;
            margin-bottom: 30px;
            padding-bottom: 15px;
            border-bottom: 2px solid #2a7d2e;
            color: #2a7d2e;
        }}

        .answer-number {{
            font-weight: bold;
            font-size: 24px;
            margin-bottom: 20px;
            color: #2a7d2e;
        }}

        .diagram-container {{
            text-align: center;
            margin: 30px 0;
            padding: 20px;
            background-color: #f0f8f0;
            border: 1px solid #2a7d2e;
            border-radius: 4px;
        }}

        .diagram-container img {{
            max-width: 100%;
            height: auto;
        }}

        .marking-points {{
            margin: 20px 0;
        }}

        .mark-point {{
            margin: 15px 0;
            padding: 10px;
            background-color: #f9f9f9;
            border-left: 3px solid #2a7d2e;
        }}

        .marks {{
            float: right;
            font-weight: bold;
            color: #2a7d2e;
        }}

        p {{
            margin: 10px 0;
        }}

        @media print {{
            body {{
                background-color: white;
                padding: 0;
            }}

            .answer-paper {{
                border: none;
                box-shadow: none;
            }}
        }}
    </style>
</head>
<body>
    <div class="answer-paper">
        <div class="header">
            MARK SCHEME / ANSWER KEY
        </div>

        {answer_html}

    </div>
</body>
</html>
"""

def main():
    """Main function"""

    OUTPUT_DIR.mkdir(exist_ok=True)

    print("IGCSE Answer/Mark Scheme Extractor")
    print("="*60)
    print(f"Source PDF: {PDF_FILE}")
    print(f"Output directory: {OUTPUT_DIR}")
    print()

    for answer_num, (start_page, end_page) in ANSWER_RANGES.items():
        answer_html = generate_html_for_answer(answer_num, start_page, end_page)

        if answer_html:
            # Wrap in template
            full_html = wrap_in_template(answer_html, answer_num)

            # Save
            output_file = OUTPUT_DIR / f"answer_{answer_num}.html"
            output_file.write_text(full_html, encoding='utf-8')
            print(f"  ✓ Saved: {output_file}")
        else:
            print(f"  ✗ Failed to generate Answer {answer_num}")

    print("\n" + "="*60)
    print("✓ Complete!")
    print(f"Files saved to: {OUTPUT_DIR}/")

if __name__ == "__main__":
    main()
