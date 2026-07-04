# 📚 Exam Paper Generator

> **Automated pipeline to convert exam PDFs (IGCSE, IB, A-Levels) into clean, searchable HTML sites**

<div align="center">

![Status](https://img.shields.io/badge/status-production%20ready-success?style=for-the-badge)
![Version](https://img.shields.io/badge/version-2.0-blue?style=for-the-badge)
![Python](https://img.shields.io/badge/python-3.7+-blue?style=for-the-badge&logo=python)

</div>

---

## 🎯 What This Does

Transform exam PDFs (IGCSE, IB, A-Levels) into professional, searchable websites with:

| Feature | Description |
|---------|-------------|
| 📄 **Semantic HTML** | Separate pages per question with proper structure |
| 🎨 **Professional Styling** | Clean, responsive exam paper design |
| 🖼️ **Smart Diagrams** | Intelligently detected and cropped images |
| ✅ **Mark Schemes** | Integrated answers with marking points |
| 📱 **Responsive** | Works on desktop, tablet, and mobile |

## 📁 Project Structure

```
exam/
├── 📖 README.md                       # You are here
│
├── 📂 pdfs/                           # Source PDF files
│   ├── *-qp.pdf                       # Question papers
│   └── *-ms.pdf                       # Mark schemes
│
├── 🔧 scripts/
│   ├── extraction/                    # Step 1-4: PDF → HTML
│   │   ├── kimi_extract_questions.py  # Extract questions
│   │   ├── kimi_extract_answers.py    # Extract answers
│   │   ├── final_diagram_pipeline.py  # Embed question diagrams
│   │   └── final_answer_diagram_pipeline.py  # Embed answer diagrams
│   │
│   └── generation/                    # Step 5: HTML → Site
│       ├── build_site_from_extracted_html.py  # Main builder
│       └── build_html_from_markdowns.py       # Utilities
│
├── 💾 data/
│   ├── extracted/                     # Raw HTML (with placeholders)
│   └── processed/                     # Final HTML (with diagrams)
│
├── ⚙️ site_input/                      # Site configuration
│   └── manifest.json                  # Structure and metadata
│
├── 🎨 site_assets/                     # Static assets
│   ├── site-premium.css               # Main stylesheet
│   └── site.js                        # Interactive features
│
└── 🌐 site_output/                     # Generated site (deploy this!)
    ├── index.html                     # Home page
    └── 2019/4BI1-1/                   # Question pages
```

<details>
<summary><b>📋 Quick Reference</b></summary>

### Generate Site from Scratch
```bash
cd scripts/extraction
python kimi_extract_questions.py
python final_diagram_pipeline.py
python kimi_extract_answers.py
python final_answer_diagram_pipeline.py
cd ../generation
python build_site_from_extracted_html.py
```

### Regenerate Site Only
```bash
cd scripts/generation
python build_site_from_extracted_html.py
```

### View Site
```bash
# Windows
start site_output/index.html

# macOS
open site_output/index.html

# Linux
xdg-open site_output/index.html
```

</details>

---

## 🚀 Getting Started

### Prerequisites

<table>
<tr>
<td width="50%">

**System Requirements**
- Python 3.7+
- pdftoppm (poppler-utils)

```bash
# Windows (Chocolatey)
choco install poppler

# macOS
brew install poppler

# Ubuntu/Debian
sudo apt-get install poppler-utils
```

</td>
<td width="50%">

**Python Dependencies**
```bash
pip install -r requirements.txt
```

Or install manually:
```bash
pip install requests Pillow python-dotenv
```

**Optional** (if pdftoppm unavailable)
```bash
pip install PyMuPDF
```

</td>
</tr>
</table>

### Configuration

1. **API Setup**
   
   Create `.env` file in project root:
   ```bash
   cp .env.template .env
   ```
   
   Add your Kimi API key:
   ```
   KIMI_API_KEY=your-api-key-here
   ```
   
   Get your key from [Moonshot AI](https://platform.moonshot.cn/)

2. **Install dependencies**
   ```bash
   pip install requests Pillow python-dotenv
   ```

---

## 📖 Complete Pipeline

### Step 1: Extract Questions
Converts question paper PDF to semantic HTML with diagram placeholders.

```bash
cd scripts/extraction
python kimi_extract_questions.py
```

**Configuration:** Edit `QUESTION_RANGES` to define page spans per question
```python
QUESTION_RANGES = {
    1: (2, 3),   # Question 1: pages 2-3
    2: (5, 7),   # Question 2: pages 5-7
    # ...
}
```

### Step 2: Embed Question Diagrams
Detects and crops diagrams, embeds them as base64 in HTML.

```bash
python final_diagram_pipeline.py
```

**Configuration:** Edit `DIAGRAM_PAGES` to specify diagram locations
```python
DIAGRAM_PAGES = {
    1: [2],      # Question 1 has diagram on page 2
    2: [5],      # Question 2 has diagram on page 5
    # ...
}
```

### Step 3: Extract Answers
Extracts mark scheme into structured HTML.

```bash
python kimi_extract_answers.py
```

### Step 4: Embed Answer Diagrams
Adds diagrams to answer pages.

```bash
python final_answer_diagram_pipeline.py
```

### Step 5: Generate Site
Builds final static site with styling and navigation.

```bash
cd ../generation
python build_site_from_extracted_html.py
```

**Output:** Complete site in `site_output/` ready to deploy!

---

## 🎨 Features

### Question Pages
- ✅ Clean, readable typography with proper hierarchy
- ✅ MCQ options styled as interactive cards
- ✅ Tables with consistent formatting
- ✅ Diagrams positioned correctly with captions
- ✅ Mark allocations clearly displayed
- ✅ Answer lines for student responses

### Answer Pages
- ✅ Marking points with clear structure
- ✅ Additional guidance sections
- ✅ Green color scheme for differentiation
- ✅ Total marks per question
- ✅ Subpart navigation

### Site Navigation
- ✅ Organized by year and paper
- ✅ Topic-based browsing
- ✅ Responsive home page
- ✅ Print-friendly styles

---

## 🔍 Technical Details

### Key Innovations

<table>
<tr>
<td width="50%">

**Percentage-Based Coordinates**
Solves DPI mismatch between Kimi analysis and image cropping
```python
# Resolution-independent
bbox_pct = {
    'left_pct': 12.5,
    'top_pct': 14.5,
    # ...
}
```

</td>
<td width="50%">

**Normalization Layer**
Bridges gap between extractor output and site CSS
```python
normalize_extracted_question_html()
normalize_extracted_answer_html()
```

</td>
</tr>
</table>

### Data Flow

```
PDF Files
   ↓
Kimi API (extraction)
   ↓
HTML + Placeholders
   ↓
Kimi API (diagram detection)
   ↓
HTML + Embedded Images
   ↓
Site Generator
   ↓
Static Website
```

---

## 🐛 Troubleshooting

<details>
<summary><b>Diagrams Not Cropping Correctly</b></summary>

- Check `DIAGRAM_PAGES` configuration matches actual page numbers
- Verify `RESOLUTION` setting (default: 200dpi)
- Ensure consistent DPI between detection and cropping
</details>

<details>
<summary><b>Styling Not Applied</b></summary>

- Verify CSS file exists in `site_assets/site-premium.css`
- Check browser console for 404 errors
- Clear browser cache and hard refresh
</details>

<details>
<summary><b>Missing Answers</b></summary>

- Verify answer exists in source mark scheme PDF
- Check extraction logs for errors
- Some answers may need manual review
</details>

<details>
<summary><b>API Errors (413 Request Too Large)</b></summary>

- Multi-page questions may exceed API limits
- Script automatically reduces resolution for large questions
- Consider splitting very large questions
</details>

---

## 📊 Project Status

| Category | Status |
|----------|--------|
| Multiple Choice | ✅ Fully Supported |
| Structured Questions | ✅ Fully Supported |
| Diagrams & Images | ✅ Fully Supported |
| Tables | ✅ Fully Supported |
| Mathematical Notation | ✅ Fully Supported |
| Graphs with Text | ⚠️ May Need Review |

---

## 🔄 Workflow Examples

### New Exam Paper
```bash
# 1. Add PDFs
cp new-exam-qp.pdf pdfs/
cp new-exam-ms.pdf pdfs/

# 2. Configure page ranges in extraction scripts
# 3. Run full pipeline (see Getting Started)
# 4. Review output in site_output/
```

### Styling Changes
```bash
# 1. Edit site_assets/site-premium.css
# 2. Regenerate site
cd scripts/generation
python build_site_from_extracted_html.py
```

### Clean Build
```bash
# Remove generated data (keeps source files)
rm -rf data/extracted/* data/processed/* site_output/*

# Run full pipeline again
```

---

## 🚀 Future Enhancements

- [ ] Batch process multiple exams
- [ ] Improved graph/chart detection
- [ ] Automatic validation checks
- [ ] Search functionality
- [ ] PDF export
- [ ] Mobile app integration
- [ ] Multi-language support
- [ ] Collaborative features

---

## 📝 Notes

### Security
- **Never commit `.env` file** - it contains your API key
- Use environment variables in production
- `.gitignore` is configured to exclude sensitive files
- Implement rate limiting for API calls

### Version Control
- `.gitignore` configured for Python projects
- Excludes generated files (`site_output/`, `data/`)
- Preserves directory structure with `.gitkeep`

### Backup Strategy
**Essential files to backup:**
- `site_input/manifest.json`
- `site_assets/site-premium.css`
- `scripts/` directory
- `pdfs/` directory

**Can be regenerated:**
- `data/` directory
- `site_output/` directory

---

## 👨‍💻 Developer

**Shaikat S.**  
*AI Engineer @ Sugarclass Ltd*

---

## 📄 License

This project is provided as-is for educational purposes.

---

<div align="center">

**Version 2.0** • Last Updated: 2026-07-05

[![Status](https://img.shields.io/badge/status-production%20ready-success?style=flat-square)](.)
[![Documentation](https://img.shields.io/badge/docs-complete-blue?style=flat-square)](.)

Made with ❤️ for better exam preparation

</div>
