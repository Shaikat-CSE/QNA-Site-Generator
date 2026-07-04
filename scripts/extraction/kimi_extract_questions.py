#!/usr/bin/env python3
"""
Use Kimi API to convert PDF pages to HTML with proper text parsing
and only diagrams as cropped images
"""

import requests
import json
import base64
from pathlib import Path
import subprocess
import shutil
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

PDF_FILE = "2019-jun-igcse-biology-edexcel-4bi1-1-0-qp.pdf"
OUTPUT_DIR = Path("questions_html_kimi")

# Question page ranges
QUESTION_RANGES = {
    1: (2, 3),
    2: (5, 7),
    3: (8, 9),
    4: (10, 10),
    5: (12, 14),
}

def extract_page_as_image(pdf_path, page_num, resolution=150):
    """Extract PDF page as PNG"""
    output_name = f"temp_kimi_page_{page_num}"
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

def generate_html_for_question(q_num, start_page, end_page):
    """Generate HTML for a question using Kimi API"""

    print(f"\nProcessing Question {q_num} (pages {start_page}-{end_page})...")

    # Use lower resolution for multi-page questions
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
    prompt = f"""You are analyzing pages {start_page}-{end_page} of an IGCSE Biology exam paper (Question {q_num}).

IMPORTANT INSTRUCTIONS:
1. Extract ALL text content and convert it to clean, semantic HTML
2. Identify diagrams/images in the pages
3. For each diagram, provide a placeholder like {{{{DIAGRAM_{q_num}_1}}}} where it should appear
4. Use proper HTML structure: headings, paragraphs, lists, answer lines
5. Preserve question parts (a), (b), sub-parts (i), (ii), and mark allocations like (4), (1)

Return ONLY valid HTML code for the question content (no <!DOCTYPE>, <html>, <head>, or <body> tags).
Use this structure:

<div class="question-number">Question {q_num}</div>
<div class="question-intro">[intro text if any]</div>
{{{{DIAGRAM_{q_num}_1}}}}
<div class="question-part">
  <span class="part-label">(a)</span> [question text]
  <span class="marks">(4)</span>
</div>
[answer lines with class="answer-line"]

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

def wrap_in_template(question_html, q_num):
    """Wrap question HTML in full page template"""

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>IGCSE Biology Question {q_num}</title>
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

        .exam-paper {{
            max-width: 900px;
            margin: 0 auto;
            background-color: white;
            border: 2px solid #333;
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
            border-bottom: 2px solid #333;
        }}

        .question-number {{
            font-weight: bold;
            font-size: 24px;
            margin-bottom: 20px;
        }}

        .question-intro {{
            margin-bottom: 20px;
            font-size: 16px;
        }}

        .diagram-container {{
            text-align: center;
            margin: 30px 0;
            padding: 20px;
            background-color: #fafafa;
            border: 1px solid #ddd;
            border-radius: 4px;
        }}

        .diagram-container img {{
            max-width: 100%;
            height: auto;
        }}

        .question-part {{
            margin: 25px 0;
            clear: both;
        }}

        .part-label {{
            font-weight: bold;
            display: inline;
        }}

        .marks {{
            float: right;
            font-weight: bold;
            color: #666;
        }}

        .answer-line {{
            border-bottom: 1px dotted #999;
            min-height: 30px;
            margin: 10px 0;
            clear: both;
        }}

        .sub-part {{
            margin: 15px 0 15px 30px;
        }}

        p {{
            margin: 10px 0;
        }}

        @media print {{
            body {{
                background-color: white;
                padding: 0;
            }}

            .exam-paper {{
                border: none;
                box-shadow: none;
            }}
        }}
    </style>
</head>
<body>
    <div class="exam-paper">
        <div class="header">
            Answer ALL questions.
        </div>

        {question_html}

    </div>
</body>
</html>
"""

def main():
    """Main function"""
    OUTPUT_DIR.mkdir(exist_ok=True)

    print("Kimi API Question Extractor")
    print("="*60)
    print("Extracting questions 1-5 with text as HTML and diagrams as images\n")

    for q_num, (start_page, end_page) in QUESTION_RANGES.items():
        question_html = generate_html_for_question(q_num, start_page, end_page)

        if question_html:
            # Wrap in template
            full_html = wrap_in_template(question_html, q_num)

            # Save
            output_file = OUTPUT_DIR / f"question_{q_num}.html"
            output_file.write_text(full_html, encoding='utf-8')
            print(f"  ✓ Saved: {output_file}")
        else:
            print(f"  ✗ Failed to generate Question {q_num}")

    print("\n" + "="*60)
    print("✓ Complete!")
    print(f"Files saved to: {OUTPUT_DIR}/")

if __name__ == "__main__":
    main()
