import os
import re
import pdfplumber
import pytesseract
from pdf2image import convert_from_path
from PIL import Image
import shutil

# --- CONFIGURATION ---
# Path to the folder containing the PDFs
SOURCE_DIR = r'C:\Users\eli\Desktop\APP'
# Path to Tesseract executable (standard Windows installation path)
pytesseract.pytesseract.tesseract_cmd = r'C:\Program Files\Tesseract-OCR\tesseract.exe'

def sanitize_filename(name):
    """Removes or replaces characters that are illegal in Windows filenames."""
    # Replace / with -
    name = name.replace('/', '-')
    # Remove other illegal characters: < > : " \ | ? *
    return re.sub(r'[<>:"\\|?*]', '', name).strip()

def extract_info_from_text(text):
    """Extracts Customer, Invoice Number, and Date from raw text using Regex."""
    info = {'customer': None, 'invoice': None, 'date': None}

    # Try to find Date: "תאריך : 04/12/2024"
    date_match = re.search(r'תאריך\s*[:]\s*(\d{2}/\d{2}/\d{4})', text)
    if date_match:
        info['date'] = date_match.group(1)

    # Try to find Invoice Number: "חשבונית מס מס' : 4837"
    invoice_match = re.search(r'חשבונית\s*מס\s*מס\'?\s*[:]\s*(\d+)', text)
    if not invoice_match:
        invoice_match = re.search(r'חשבונית\s*מס\s*(\d+)', text)

    if invoice_match:
        info['invoice'] = invoice_match.group(1)

    # Try to find Customer Name: "לכבוד : רוזן משה (רונילה)"
    customer_match = re.search(r'לכבוד\s*[:]\s*(.+)', text)
    if customer_match:
        # Take the first line after "לכבוד :"
        customer_name = customer_match.group(1).split('\n')[0].strip()
        info['customer'] = customer_name

    return info

def process_pdf(pdf_path):
    print(f"Processing: {os.path.basename(pdf_path)}...")

    full_text = ""

    # 1. Attempt direct text extraction (fast)
    try:
        with pdfplumber.open(pdf_path) as pdf:
            for page in pdf.pages:
                page_text = page.extract_text()
                if page_text:
                    full_text += page_text + "\n"
    except Exception as e:
        print(f"  Error reading text directly: {e}")

    # 2. If direct extraction failed or yielded very little text, use OCR
    if len(full_text.strip()) < 20:
        print("  Direct text extraction failed or empty. Using OCR...")
        try:
            # Convert first page to image for OCR
            images = convert_from_path(pdf_path, first_page=1, last_page=1)
            if images:
                # OCR with Hebrew and English support
                full_text = pytesseract.image_to_string(images[0], lang='heb+eng')
        except Exception as e:
            print(f"  OCR Error: {e}")

    # 3. Extract information
    info = extract_info_from_text(full_text)

    if info['customer'] and info['invoice'] and info['date']:
        new_name = f"{info['customer']} - {info['invoice']} - {info['date']}.pdf"
        new_name = sanitize_filename(new_name)

        target_path = os.path.join(SOURCE_DIR, new_name)

        # Avoid overwriting existing files
        if os.path.exists(target_path) and target_path.lower() != pdf_path.lower():
            base, ext = os.path.splitext(new_name)
            counter = 1
            while os.path.exists(os.path.join(SOURCE_DIR, f"{base}_{counter}{ext}")):
                counter += 1
            target_path = os.path.join(SOURCE_DIR, f"{base}_{counter}{ext}")

        return target_path
    else:
        print(f"  Could not extract all info: {info}")
        return None

def main():
    if not os.path.exists(SOURCE_DIR):
        print(f"Error: Directory {SOURCE_DIR} not found.")
        return

    files = [f for f in os.listdir(SOURCE_DIR) if f.lower().endswith('.pdf')]
    print(f"Found {len(files)} PDF files.")

    for filename in files:
        old_path = os.path.join(SOURCE_DIR, filename)
        new_path = process_pdf(old_path)

        if new_path:
            try:
                os.rename(old_path, new_path)
                print(f"  Renamed to: {os.path.basename(new_path)}")
            except Exception as e:
                print(f"  Error renaming file: {e}")
        else:
            print(f"  Skipping {filename} (missing info)")

if __name__ == "__main__":
    main()
