# 📄 Document & Table Q&A Chatbot

An intelligent command-line chatbot that lets you load documents, tables, and charts, then ask questions about them in natural language. Powered by AI to understand PDFs, images, spreadsheets, and extract data from charts and graphs.

---

## 🌟 Features

### 📚 Document Analysis
- **Supported formats**: PDF, DOCX, TXT, MD, code files (`.py`, `.js`, `.html`, etc.)
- **OCR for scanned documents**: Automatically extracts text from images and scanned PDFs
- **Knowledge Graph**: Builds intelligent connections between concepts for better Q&A
- **Multi-modal**: Handles documents with embedded images and charts

### 📊 Table/Data Analysis
- **Supported formats**: CSV, XLSX, XLS
- **Natural Language Queries**: Ask questions in plain English, get SQL results
  - *"Show me the top 10 sales"* → Generates and runs SQL automatically
  - *"What's the average revenue by region?"* → Calculates aggregations
- **Manual SQL**: Run your own SQL queries with `/sql` command
- **Data exploration**: View schema, preview data, export results

### 📈 Chart/Graph Extraction (Advanced)
- **AI-powered chart reading**: Extracts structured data from chart images
- **Supported chart types**: Bar charts, line graphs, pie charts, histograms, stacked bars
- **Anti-hallucination safeguards**: Conservative extraction with confidence scoring
- **Query chart data**: Once extracted, query chart data like any other table

---

## 🚀 Installation

### 1. Prerequisites
- **Python 3.8+** installed on your system
- **pip** (Python package manager)

### 2. Clone or Download
```bash
git clone <your-repo-url>
cd document-table-chatbot
```

### 3. Install Dependencies
```bash
pip install -r requirements.txt
```

**Required packages:**
```
openai
python-dotenv
pandas
pillow
PyPDF2
pymupdf
pdfplumber
python-docx
openpyxl
xlrd
pytesseract
google-cloud-vision
fast-graphrag
sqlite3
```

### 4. Optional: Install Tesseract OCR
For better OCR on scanned documents:

**Windows:**
- Download from: https://github.com/UB-Mannheim/tesseract/wiki
- Install and add to PATH

**Mac:**
```bash
brew install tesseract
```

**Linux:**
```bash
sudo apt-get install tesseract-ocr
```

---

## 🔑 Getting API Keys

### OpenAI API Key (Required)

1. **Sign up for OpenAI**
   - Go to: https://platform.openai.com/signup
   - Create an account (requires email verification)

2. **Add payment method**
   - Go to: https://platform.openai.com/account/billing
   - Add a credit card (you'll get free credits to start)
   - Set up billing limits to control spending

3. **Generate API key**
   - Go to: https://platform.openai.com/api-keys
   - Click **"Create new secret key"**
   - Give it a name (e.g., "Document Chatbot")
   - **Copy the key immediately** (you won't see it again!)
   - Save it somewhere safe

4. **Pricing** (as of 2025)
   - GPT-4.1: ~$2.50 per 1M input tokens, ~$10 per 1M output tokens
   - GPT-4o (vision): ~$2.50 per 1M input tokens, ~$10 per 1M output tokens
   - Budget-friendly: Start with $5-10 credit for testing

### Google Cloud Vision API (Optional - for better OCR)

1. **Create Google Cloud account**
   - Go to: https://console.cloud.google.com
   - Sign up with your Google account
   - Enable billing (free tier available: 1,000 OCR calls/month)

2. **Create a project**
   - Click "Select a project" → "New Project"
   - Name it (e.g., "Document-OCR")

3. **Enable Vision API**
   - Go to: https://console.cloud.google.com/apis/library
   - Search for "Cloud Vision API"
   - Click "Enable"

4. **Create service account credentials**
   - Go to: https://console.cloud.google.com/iam-admin/serviceaccounts
   - Click "Create Service Account"
   - Name: "ocr-service"
   - Role: "Cloud Vision API User"
   - Click "Create Key" → JSON format
   - Download the JSON file

5. **Set environment variable**
   ```bash
   export GOOGLE_APPLICATION_CREDENTIALS="/path/to/your/credentials.json"
   ```

---

## ⚙️ Configuration

### Create `.env` file
In the root directory, create a file named `.env`:

```env
# Required
OPENAI_API_KEY=sk-proj-xxxxxxxxxxxxxxxxxxxxxxxxxxxxx

# Optional (for Google Vision OCR)
GOOGLE_APPLICATION_CREDENTIALS=/path/to/google-credentials.json
```

**Alternative:** The app will prompt you for the OpenAI API key if `.env` is not found.

---

## 🎮 Usage

### Starting the Chatbot
```bash
python main.py
```

You'll see the welcome screen:
```
============================================================
 📄 DOCUMENT & TABLE Q&A CHATBOT
============================================================

💡 Quick Start:
   • Load a document: /load path/to/file.pdf
   • Load a table: /load path/to/data.csv
   • Get help: /help or just type 'help'
   • Exit: /quit
```

---

## 📖 Commands Reference

### File Operations
| Command | Description | Example |
|---------|-------------|---------|
| `/load <path>` | Load a document or table | `/load reports/q4_sales.pdf` |
| `/info` | Show current file information | `/info` |
| `/clear` | Clear chat history | `/clear` |
| `/quit` or `/exit` | Exit the program | `/quit` |

### Table Operations (when CSV/Excel loaded)
| Command | Description | Example |
|---------|-------------|---------|
| `/schema` | View column names | `/schema` |
| `/head [n]` | Show first n rows (default: 5) | `/head 10` |
| `/sql <query>` | Run raw SQL query | `/sql SELECT * FROM data WHERE price > 100` |
| `/table <n>` | Select table from multi-table document | `/table 2` |

### Natural Language Queries
Just type your question naturally:
- *"What is this document about?"*
- *"Show me the top 10 records"*
- *"What's the average price by category?"*
- *"How many unique customers are there?"*
- *"help"* - See what you can ask
- *"examples"* - View sample questions for your data

---

## 💡 Usage Examples

### Example 1: Analyzing a PDF Report
```bash
💬 Ask me anything: /load reports/annual_report.pdf

📝 Answer:
✅ Document loaded!

💬 Ask me anything: What are the key findings?

📝 Answer:
The annual report highlights three key findings:
1. Revenue increased 23% year-over-year...
2. Customer retention improved to 94%...
3. New product lines contributed $12M...
```

### Example 2: Querying a CSV
```bash
💬 Ask me anything: /load data/sales.csv

✅ Table loaded successfully!

📊 Quick Overview:
   • 1,250 rows × 8 columns
   • Columns: Date, Region, Product, Sales, Quantity, ...

💬 Ask me anything: Show me the top 5 products by sales

SQL:
SELECT Product, SUM(Sales) as Total_Sales 
FROM data 
GROUP BY Product 
ORDER BY Total_Sales DESC 
LIMIT 5;

Product         | Total_Sales
----------------|------------
Widget Pro      | 125,430.50
Super Gadget    | 98,750.25
Premium Kit     | 87,320.00
...
```

### Example 3: Extracting Data from Charts
```bash
💬 Ask me anything: /load charts/revenue_chart.png

📊 Analyzing image for chart data...
  📈 Chart detected in image 1 (type: bar)
  📊 Extracting data from chart 1...
    ✅ Extracted 12 data points from chart 1

✅ Successfully extracted data from 1 chart(s)

📝 Chart/Graph Image: revenue_chart.png

✅ Successfully extracted data from chart!

Bar Chart: 2024 Revenue by Quarter
  - 12 data points extracted
  - Columns: chart_id, chart_type, chart_title, category, value, ...

You can now query this data using natural language or SQL commands!

💬 Ask me anything: What was the highest revenue quarter?

SQL:
SELECT category, value 
FROM data 
ORDER BY value DESC 
LIMIT 1;

category | value
---------|--------
Q3 2024  | 2,450,000
```

### Example 4: Multi-table PDF
```bash
💬 Ask me anything: /load reports/financial_summary.pdf

📄 Document loaded with 3 dataset(s) extracted!

  Table 1: 45 rows × 6 columns
  Table 2: 28 rows × 4 columns
  Chart 1: Bar Chart - 'Revenue Growth' (12 data points)

💡 To query a specific dataset, use:
   /table [number] - Load dataset for querying
   Or ask questions about the document naturally!

💬 Ask me anything: /table 1

✓ Table 1 loaded for querying!

💬 Ask me anything: Show me records where revenue > 100000
```

---

## 🎯 Tips & Best Practices

### For Documents
- **Scanned PDFs**: The chatbot automatically uses OCR if no text is detected
- **Large documents**: Knowledge graph building may take 30-60 seconds
- **Multiple questions**: Chat history is maintained for context
- **Images in PDFs**: Charts and graphs are automatically detected and extracted

### For Tables
- **Column names**: Use `/schema` to see exact column names
- **Examples**: Type `help` or `examples` after loading a table for query ideas
- **Natural language**: You don't need to know SQL - just ask naturally
- **Aggregations**: Use words like "total", "average", "count", "sum"
- **Sorting**: Use "top 10", "highest", "lowest", "sort by"
- **Filtering**: Use "where", "greater than", "less than", "equals"

### For Charts
- **Best quality**: Use high-resolution images (at least 800×600 pixels)
- **Supported types**: Bar, line, pie, scatter, histogram, stacked bar
- **Unclear charts**: If extraction fails, the chatbot will explain why
- **Estimated values**: Some values may be marked as "estimated" if read from positions
- **Multiple charts**: PDFs with multiple charts let you choose which to query

---

## 🛠️ Troubleshooting

### "FileNotFoundError: File not found"
- Check the file path is correct
- Use absolute paths or relative to where you run `python main.py`
- Windows users: Use forward slashes `/` or escape backslashes `\\`

### "OpenAI API key not found"
- Create a `.env` file in the root directory
- Add: `OPENAI_API_KEY=your-key-here`
- Or enter the key when prompted at startup

### "Missing required package for .xlsx files"
```bash
pip install openpyxl
```

### "Google Vision API error"
- Make sure you've enabled the Cloud Vision API in Google Cloud Console
- Set the `GOOGLE_APPLICATION_CREDENTIALS` environment variable
- Or the app will fall back to Tesseract OCR

### "Could not generate a valid SQL query"
- Try being more specific about column names (use `/schema`)
- Type `help` to see what kinds of questions work well
- Use `/sql` to write SQL manually if needed

### "No tables found in PDF"
- The PDF might not have structured tables
- Tables might be in image format (use chart extraction instead)
- Try using pdfplumber-compatible PDFs

---

## 🔒 Security & Privacy

- **API keys**: Never commit `.env` file to git (add to `.gitignore`)
- **Data privacy**: Your documents are sent to OpenAI/Google for processing
- **Local processing**: Chat history and SQL queries run locally
- **API key safety**: Keys are loaded from environment variables only
