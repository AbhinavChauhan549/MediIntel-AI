
from pathlib import Path

import fitz
import cv2
import numpy as np

from paddleocr import PaddleOCR


# Initialize OCR once, not for every page
ocr_engine = None


def get_ocr_engine():

    global ocr_engine

    if ocr_engine is None:

        ocr_engine = PaddleOCR(
            use_angle_cls=True,
            lang="en"
        )

    return ocr_engine


# Image preprocessing
def preprocess_image(image):

    # Convert to grayscale
    gray = cv2.cvtColor(
        image,
        cv2.COLOR_BGR2GRAY
    )

    # Resize small images
    height, width = gray.shape

    if width < 1500:

        scale = 1500 / width

        gray = cv2.resize(
            gray,
            None,
            fx=scale,
            fy=scale,
            interpolation=cv2.INTER_CUBIC
        )

    # Apply thresholding
    processed = cv2.threshold(
        gray,
        0,
        255,
        cv2.THRESH_BINARY + cv2.THRESH_OTSU
    )[1]

    return processed


# Extract text using PaddleOCR
def extract_with_ocr(image):

    engine = get_ocr_engine()

    processed_image = preprocess_image(image)

    results = engine.ocr(
        processed_image,
        cls=True
    )

    extracted_lines = []

    if results and results[0]:

        for line in results[0]:

            text = line[1][0]

            if text:
                extracted_lines.append(text)

    return "\n".join(extracted_lines)


# Convert PDF page to image
def pdf_page_to_image(page):

    pix = page.get_pixmap(
        matrix=fitz.Matrix(2, 2),
        alpha=False
    )

    image = np.frombuffer(
        pix.samples,
        dtype=np.uint8
    )

    image = image.reshape(
        pix.height,
        pix.width,
        pix.n
    )

    return cv2.cvtColor(
        image,
        cv2.COLOR_RGB2BGR
    )


# Process digital and scanned PDFs
def extract_pdf(file_path: Path):

    extracted_pages = []

    pdf = fitz.open(file_path)

    try:

        for page_index, page in enumerate(pdf):

            # First attempt: digital text extraction
            text = page.get_text("text").strip()

            extraction_method = "pymupdf"

            # Fallback to OCR for scanned or nearly empty pages
            if len(text) < 30:

                image = pdf_page_to_image(page)

                text = extract_with_ocr(image)

                extraction_method = "paddleocr"

            extracted_pages.append({

                "page_number": page_index + 1,

                "extracted_text": text,

                "extraction_method": extraction_method

            })

    finally:

        pdf.close()

    return extracted_pages


# Process image documents
def extract_image(file_path: Path):

    image = cv2.imread(str(file_path))

    if image is None:

        raise ValueError("Unable to read image file")

    text = extract_with_ocr(image)

    return [{
        "page_number": 1,
        "extracted_text": text,
        "extraction_method": "paddleocr"
    }]


# Main processing function
def extract_document_pages(file_path: Path):

    extension = file_path.suffix.lower()

    if extension == ".pdf":

        return extract_pdf(file_path)

    elif extension in [".jpg", ".jpeg", ".png", ".webp"]:

        return extract_image(file_path)

    else:

        raise ValueError("Unsupported document format")
