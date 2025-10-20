"""
Advanced File Processing System
نظام معالجة الملفات المتقدم والشامل
يدعم جميع الصيغ واللغات بدقة عالية
"""

import os
import io
import json
import logging
from typing import Dict, List, Optional, Tuple, Any
from pathlib import Path
import mimetypes
import chardet

# Document processing libraries
import PyPDF2
import pdf2image
import pytesseract
from PIL import Image
import docx
import pptx
import openpyxl
import pandas as pd
import xml.etree.ElementTree as ET

# Advanced text processing
import re
import unicodedata
from langdetect import detect, DetectorFactory
from langdetect.lang_detect_exception import LangDetectException

# OCR and image processing
import cv2
import numpy as np
from skimage import exposure, filters
import easyocr

# Set up logging
logger = logging.getLogger(__name__)

# Import AI text corrector
try:
    from app.shared.text_corrector import text_corrector
    AI_CORRECTOR_AVAILABLE = True
except ImportError:
    AI_CORRECTOR_AVAILABLE = False
    logger.warning("AI text corrector not available, using fallback methods")

# Set seed for consistent language detection
DetectorFactory.seed = 0

class AdvancedFileProcessor:
    """
    Advanced file processor supporting all formats and languages
    معالج ملفات متقدم يدعم جميع الصيغ واللغات
    """
    
    def __init__(self):
        self.supported_formats = {
            # Text formats
            '.txt': self._process_text,
            '.md': self._process_text,
            '.rtf': self._process_rtf,
            
            # PDF formats
            '.pdf': self._process_pdf,
            
            # Microsoft Office
            '.docx': self._process_docx,
            '.doc': self._process_doc,
            '.pptx': self._process_pptx,
            '.ppt': self._process_ppt,
            '.xlsx': self._process_xlsx,
            '.xls': self._process_xls,
            
            # Data formats
            '.json': self._process_json,
            '.csv': self._process_csv,
            '.xml': self._process_xml,
            '.html': self._process_html,
            '.htm': self._process_html,
            
            # Image formats (OCR)
            '.png': self._process_image,
            '.jpg': self._process_image,
            '.jpeg': self._process_image,
            '.tiff': self._process_image,
            '.bmp': self._process_image,
        }
        
        # Language detection mapping
        self.language_mapping = {
            'ar': 'Arabic',
            'en': 'English',
            'fr': 'French',
            'es': 'Spanish',
            'de': 'German',
            'it': 'Italian',
            'pt': 'Portuguese',
            'ru': 'Russian',
            'zh': 'Chinese',
            'ja': 'Japanese',
            'ko': 'Korean',
            'hi': 'Hindi',
            'tr': 'Turkish',
            'fa': 'Persian',
            'ur': 'Urdu',
        }
        
        # Initialize OCR readers for different languages
        self.ocr_readers = {}
        self._initialize_ocr_readers()
    
    def _initialize_ocr_readers(self):
        """Initialize OCR readers for different languages"""
        try:
            # Initialize EasyOCR with Arabic and English only
            self.ocr_readers['multilingual'] = easyocr.Reader([
                'ar', 'en'
            ])
            logger.info("EasyOCR multilingual reader initialized")
        except Exception as e:
            logger.warning(f"Failed to initialize EasyOCR: {e}")
            self.ocr_readers['multilingual'] = None
    
    def process_file(self, file_path: str, file_content: bytes = None) -> Dict[str, Any]:
        """
        Process any file format with comprehensive support
        معالجة أي صيغة ملف مع دعم شامل
        """
        try:
            file_path = Path(file_path)
            file_extension = file_path.suffix.lower()
            
            if file_extension not in self.supported_formats:
                raise ValueError(f"Unsupported file format: {file_extension}")
            
            logger.info(f"Processing file: {file_path.name} ({file_extension})")
            
            # Read file content if not provided
            if file_content is None:
                with open(file_path, 'rb') as f:
                    file_content = f.read()
            
            # Process the file
            result = self.supported_formats[file_extension](file_content, file_path)
            
            # Enhance result with metadata
            result = self._enhance_result(result, file_path, file_content)
            
            logger.info(f"Successfully processed: {file_path.name}")
            return result
            
        except Exception as e:
            logger.error(f"Error processing file {file_path}: {e}")
            return {
                'success': False,
                'error': str(e),
                'file_name': str(file_path),
                'file_type': file_extension,
                'text': '',
                'metadata': {}
            }
    
    def _enhance_result(self, result: Dict, file_path: Path, file_content: bytes) -> Dict:
        """Enhance processing result with additional metadata"""
        if not result.get('success', True):
            return result
        
        # Detect language
        text = result.get('text', '')
        if text:
            detected_language = self._detect_language(text)
            result['detected_language'] = detected_language
            result['language_name'] = self.language_mapping.get(detected_language, 'Unknown')
        
        # Add file metadata
        result['file_name'] = file_path.name
        result['file_size'] = len(file_content)
        result['file_extension'] = file_path.suffix.lower()
        
        # Add processing metadata
        result['processing_timestamp'] = str(pd.Timestamp.now())
        result['processor_version'] = '2.0.0'
        
        return result
    
    def _detect_language(self, text: str) -> str:
        """Detect text language with high accuracy"""
        try:
            # Clean text for better detection
            clean_text = re.sub(r'[^\w\s]', '', text)
            clean_text = clean_text.strip()
            
            if len(clean_text) < 10:
                return 'en'  # Default to English for short text
            
            # Detect language
            detected = detect(clean_text)
            return detected
            
        except (LangDetectException, Exception) as e:
            logger.warning(f"Language detection failed: {e}")
            return 'en'  # Default to English
    
    def _process_text(self, content: bytes, file_path: Path) -> Dict[str, Any]:
        """Process plain text files"""
        try:
            # Try to detect encoding
            detected = chardet.detect(content)
            encoding = detected.get('encoding', 'utf-8')
            confidence = detected.get('confidence', 0)
            
            # Try different encodings
            encodings_to_try = [encoding, 'utf-8', 'utf-16', 'latin-1', 'cp1252']
            
            text = None
            for enc in encodings_to_try:
                try:
                    text = content.decode(enc)
                    break
                except (UnicodeDecodeError, UnicodeError):
                    continue
            
            if text is None:
                # Last resort: decode with errors='replace'
                text = content.decode('utf-8', errors='replace')
            
            # Clean and normalize text
            text = self._clean_text(text)
            
            return {
                'success': True,
                'text': text,
                'metadata': {
                    'encoding': encoding,
                    'confidence': confidence,
                    'file_type': 'text'
                }
            }
            
        except Exception as e:
            return {'success': False, 'error': str(e), 'text': '', 'metadata': {}}
    
    def _process_rtf(self, content: bytes, file_path: Path) -> Dict[str, Any]:
        """Process RTF files"""
        try:
            # For now, treat RTF as text (can be enhanced with rtf library)
            return self._process_text(content, file_path)
        except Exception as e:
            return {'success': False, 'error': str(e), 'text': '', 'metadata': {}}
    
    def _process_pdf(self, content: bytes, file_path: Path) -> Dict[str, Any]:
        """Process PDF files with OCR fallback"""
        try:
            text = ""
            metadata = {'file_type': 'pdf', 'pages': 0, 'has_ocr': False}
            
            # Method 1: Try PyPDF2 for text-based PDFs
            try:
                pdf_reader = PyPDF2.PdfReader(io.BytesIO(content))
                pages_text = []
                
                for page_num, page in enumerate(pdf_reader.pages):
                    try:
                        page_text = page.extract_text()
                        if page_text.strip():
                            pages_text.append(page_text)
                    except Exception as e:
                        logger.warning(f"Error extracting text from page {page_num}: {e}")
                
                if pages_text:
                    # Basic text cleaning only
                    cleaned_pages = []
                    for page_text in pages_text:
                        cleaned_text = self._clean_text(page_text)
                        cleaned_pages.append(cleaned_text)
                    
                    text = '\n\n'.join(cleaned_pages)
                    metadata['pages'] = len(cleaned_pages)
                    metadata['extraction_method'] = 'PyPDF2'
            
            except Exception as e:
                logger.warning(f"PyPDF2 failed: {e}")
            
            # Method 2: If text extraction failed or text is too short, use OCR
            if not text or len(text.strip()) < 50:
                try:
                    logger.info("Using OCR for PDF processing")
                    images = pdf2image.convert_from_bytes(content, dpi=300)
                    ocr_texts = []
                    
                    for i, image in enumerate(images):
                        try:
                            ocr_result = self._perform_ocr(image)
                            if ocr_result:
                                ocr_texts.append(ocr_result)
                        except Exception as e:
                            logger.warning(f"OCR failed for page {i}: {e}")
                    
                    if ocr_texts:
                        # Basic text cleaning for OCR results
                        cleaned_ocr_texts = []
                        for ocr_text in ocr_texts:
                            cleaned_text = self._clean_text(ocr_text)
                            cleaned_ocr_texts.append(cleaned_text)
                        
                        text = '\n\n'.join(cleaned_ocr_texts)
                        metadata['has_ocr'] = True
                        metadata['extraction_method'] = 'OCR'
                        metadata['pages'] = len(cleaned_ocr_texts)
                
                except Exception as e:
                    logger.warning(f"OCR failed: {e}")
            
            if not text:
                raise Exception("No text could be extracted from PDF")
            
            # Clean text
            text = self._clean_text(text)
            
            return {
                'success': True,
                'text': text,
                'metadata': metadata
            }
            
        except Exception as e:
            return {'success': False, 'error': str(e), 'text': '', 'metadata': {}}
    
    def _process_docx(self, content: bytes, file_path: Path) -> Dict[str, Any]:
        """Process DOCX files"""
        try:
            doc = docx.Document(io.BytesIO(content))
            text_parts = []
            
            # Extract text from paragraphs
            for paragraph in doc.paragraphs:
                if paragraph.text.strip():
                    text_parts.append(paragraph.text)
            
            # Extract text from tables
            for table in doc.tables:
                for row in table.rows:
                    row_text = []
                    for cell in row.cells:
                        if cell.text.strip():
                            row_text.append(cell.text.strip())
                    if row_text:
                        text_parts.append(' | '.join(row_text))
            
            text = '\n'.join(text_parts)
            text = self._clean_text(text)
            
            return {
                'success': True,
                'text': text,
                'metadata': {
                    'file_type': 'docx',
                    'paragraphs': len(doc.paragraphs),
                    'tables': len(doc.tables)
                }
            }
            
        except Exception as e:
            return {'success': False, 'error': str(e), 'text': '', 'metadata': {}}
    
    def _process_doc(self, content: bytes, file_path: Path) -> Dict[str, Any]:
        """Process DOC files (legacy Word format)"""
        try:
            # For DOC files, we'll use a different approach
            # This is a simplified version - can be enhanced with python-docx2txt
            return self._process_text(content, file_path)
        except Exception as e:
            return {'success': False, 'error': str(e), 'text': '', 'metadata': {}}
    
    def _process_pptx(self, content: bytes, file_path: Path) -> Dict[str, Any]:
        """Process PPTX files"""
        try:
            prs = pptx.Presentation(io.BytesIO(content))
            text_parts = []
            
            for slide_num, slide in enumerate(prs.slides):
                slide_text = []
                
                # Extract text from shapes
                for shape in slide.shapes:
                    if hasattr(shape, "text") and shape.text.strip():
                        slide_text.append(shape.text.strip())
                
                if slide_text:
                    text_parts.append(f"Slide {slide_num + 1}:\n" + '\n'.join(slide_text))
            
            text = '\n\n'.join(text_parts)
            text = self._clean_text(text)
            
            return {
                'success': True,
                'text': text,
                'metadata': {
                    'file_type': 'pptx',
                    'slides': len(prs.slides)
                }
            }
            
        except Exception as e:
            return {'success': False, 'error': str(e), 'text': '', 'metadata': {}}
    
    def _process_ppt(self, content: bytes, file_path: Path) -> Dict[str, Any]:
        """Process PPT files (legacy PowerPoint format)"""
        try:
            # Simplified processing for legacy PPT
            return self._process_text(content, file_path)
        except Exception as e:
            return {'success': False, 'error': str(e), 'text': '', 'metadata': {}}
    
    def _process_xlsx(self, content: bytes, file_path: Path) -> Dict[str, Any]:
        """Process XLSX files"""
        try:
            workbook = openpyxl.load_workbook(io.BytesIO(content))
            text_parts = []
            
            for sheet_name in workbook.sheetnames:
                sheet = workbook[sheet_name]
                sheet_text = [f"Sheet: {sheet_name}"]
                
                for row in sheet.iter_rows(values_only=True):
                    row_text = []
                    for cell in row:
                        if cell is not None and str(cell).strip():
                            row_text.append(str(cell).strip())
                    if row_text:
                        sheet_text.append(' | '.join(row_text))
                
                if len(sheet_text) > 1:
                    text_parts.append('\n'.join(sheet_text))
            
            text = '\n\n'.join(text_parts)
            text = self._clean_text(text)
            
            return {
                'success': True,
                'text': text,
                'metadata': {
                    'file_type': 'xlsx',
                    'sheets': list(workbook.sheetnames)
                }
            }
            
        except Exception as e:
            return {'success': False, 'error': str(e), 'text': '', 'metadata': {}}
    
    def _process_xls(self, content: bytes, file_path: Path) -> Dict[str, Any]:
        """Process XLS files (legacy Excel format)"""
        try:
            # Use pandas for XLS files
            df_dict = pd.read_excel(io.BytesIO(content), sheet_name=None)
            text_parts = []
            
            for sheet_name, df in df_dict.items():
                sheet_text = [f"Sheet: {sheet_name}"]
                
                # Convert DataFrame to text
                for _, row in df.iterrows():
                    row_text = []
                    for value in row:
                        if pd.notna(value) and str(value).strip():
                            row_text.append(str(value).strip())
                    if row_text:
                        sheet_text.append(' | '.join(row_text))
                
                if len(sheet_text) > 1:
                    text_parts.append('\n'.join(sheet_text))
            
            text = '\n\n'.join(text_parts)
            text = self._clean_text(text)
            
            return {
                'success': True,
                'text': text,
                'metadata': {
                    'file_type': 'xls',
                    'sheets': list(df_dict.keys())
                }
            }
            
        except Exception as e:
            return {'success': False, 'error': str(e), 'text': '', 'metadata': {}}
    
    def _process_json(self, content: bytes, file_path: Path) -> Dict[str, Any]:
        """Process JSON files"""
        try:
            data = json.loads(content.decode('utf-8'))
            
            # Convert JSON to readable text
            text = self._json_to_text(data)
            text = self._clean_text(text)
            
            return {
                'success': True,
                'text': text,
                'metadata': {
                    'file_type': 'json',
                    'structure': self._get_json_structure(data)
                }
            }
            
        except Exception as e:
            return {'success': False, 'error': str(e), 'text': '', 'metadata': {}}
    
    def _process_csv(self, content: bytes, file_path: Path) -> Dict[str, Any]:
        """Process CSV files"""
        try:
            df = pd.read_csv(io.BytesIO(content))
            
            # Convert DataFrame to text
            text_parts = []
            
            # Add headers
            headers = ' | '.join(df.columns.astype(str))
            text_parts.append(headers)
            
            # Add data rows
            for _, row in df.iterrows():
                row_text = ' | '.join([str(val) if pd.notna(val) else '' for val in row])
                text_parts.append(row_text)
            
            text = '\n'.join(text_parts)
            text = self._clean_text(text)
            
            return {
                'success': True,
                'text': text,
                'metadata': {
                    'file_type': 'csv',
                    'rows': len(df),
                    'columns': len(df.columns)
                }
            }
            
        except Exception as e:
            return {'success': False, 'error': str(e), 'text': '', 'metadata': {}}
    
    def _process_xml(self, content: bytes, file_path: Path) -> Dict[str, Any]:
        """Process XML files"""
        try:
            root = ET.fromstring(content)
            text = self._xml_to_text(root)
            text = self._clean_text(text)
            
            return {
                'success': True,
                'text': text,
                'metadata': {
                    'file_type': 'xml',
                    'root_tag': root.tag
                }
            }
            
        except Exception as e:
            return {'success': False, 'error': str(e), 'text': '', 'metadata': {}}
    
    def _process_html(self, content: bytes, file_path: Path) -> Dict[str, Any]:
        """Process HTML files"""
        try:
            from bs4 import BeautifulSoup
            
            soup = BeautifulSoup(content, 'html.parser')
            
            # Remove script and style elements
            for script in soup(["script", "style"]):
                script.decompose()
            
            # Get text
            text = soup.get_text()
            text = self._clean_text(text)
            
            return {
                'success': True,
                'text': text,
                'metadata': {
                    'file_type': 'html',
                    'title': soup.title.string if soup.title else None
                }
            }
            
        except Exception as e:
            return {'success': False, 'error': str(e), 'text': '', 'metadata': {}}
    
    def _process_image(self, content: bytes, file_path: Path) -> Dict[str, Any]:
        """Process image files with OCR"""
        try:
            image = Image.open(io.BytesIO(content))
            
            # Perform OCR
            text = self._perform_ocr(image)
            
            if not text:
                raise Exception("No text found in image")
            
            text = self._clean_text(text)
            
            return {
                'success': True,
                'text': text,
                'metadata': {
                    'file_type': 'image',
                    'dimensions': image.size,
                    'mode': image.mode,
                    'has_ocr': True
                }
            }
            
        except Exception as e:
            return {'success': False, 'error': str(e), 'text': '', 'metadata': {}}
    
    def _perform_ocr(self, image: Image.Image) -> str:
        """Perform OCR on image with multiple methods"""
        try:
            # Method 1: EasyOCR (multilingual)
            if self.ocr_readers.get('multilingual'):
                try:
                    # Convert PIL image to numpy array
                    img_array = np.array(image)
                    
                    # Perform OCR
                    results = self.ocr_readers['multilingual'].readtext(img_array)
                    
                    # Extract text
                    text_parts = []
                    for (bbox, text, confidence) in results:
                        if confidence > 0.5:  # Filter low confidence results
                            text_parts.append(text)
                    
                    if text_parts:
                        # Clean and fix Arabic text direction
                        cleaned_text = self._clean_text('\n'.join(text_parts))
                        return cleaned_text
                
                except Exception as e:
                    logger.warning(f"EasyOCR failed: {e}")
            
            # Method 2: Tesseract (fallback)
            try:
                # Preprocess image for better OCR
                processed_image = self._preprocess_image_for_ocr(image)
                
                # Perform OCR with Tesseract
                text = pytesseract.image_to_string(processed_image, lang='ara+eng')
                
                if text.strip():
                    # Clean and fix Arabic text direction
                    cleaned_text = self._clean_text(text)
                    return cleaned_text
                
            except Exception as e:
                logger.warning(f"Tesseract failed: {e}")
            
            return ""
            
        except Exception as e:
            logger.error(f"OCR failed: {e}")
            return ""
    
    def _preprocess_image_for_ocr(self, image: Image.Image) -> Image.Image:
        """Preprocess image for better OCR results"""
        try:
            # Convert to numpy array
            img_array = np.array(image)
            
            # Convert to grayscale if needed
            if len(img_array.shape) == 3:
                img_array = cv2.cvtColor(img_array, cv2.COLOR_RGB2GRAY)
            
            # Apply image enhancement
            # 1. Noise reduction
            img_array = cv2.medianBlur(img_array, 3)
            
            # 2. Contrast enhancement
            img_array = exposure.equalize_adapthist(img_array)
            
            # 3. Sharpening
            kernel = np.array([[-1,-1,-1], [-1,9,-1], [-1,-1,-1]])
            img_array = cv2.filter2D(img_array, -1, kernel)
            
            # Convert back to PIL Image
            return Image.fromarray((img_array * 255).astype(np.uint8))
            
        except Exception as e:
            logger.warning(f"Image preprocessing failed: {e}")
            return image
    
    def _clean_text(self, text: str) -> str:
        """Clean and normalize text with AI-powered correction"""
        if not text:
            return ""
        
        # Remove extra whitespace
        text = re.sub(r'\s+', ' ', text)
        
        # Remove control characters
        text = ''.join(char for char in text if unicodedata.category(char)[0] != 'C' or char in '\n\t')
        
        # Normalize unicode
        text = unicodedata.normalize('NFKC', text)
        
        # Use AI correction if available and text is substantial
        if False and AI_CORRECTOR_AVAILABLE and len(text.strip()) > 50:
            try:
                # Detect language for better correction
                detected_lang = self._detect_language(text)
                
                # Use AI to correct the text
                import asyncio
                loop = asyncio.new_event_loop()
                asyncio.set_event_loop(loop)
                try:
                    correction_result = loop.run_until_complete(
                        text_corrector.correct_text(text, detected_lang)
                    )
                    
                    if correction_result["success"] and correction_result["confidence"] > 0.7:
                        logger.info(f"AI text correction applied: {correction_result['changes_made']} changes, confidence: {correction_result['confidence']:.2f}")
                        text = correction_result["corrected_text"]
                    else:
                        logger.warning("AI correction failed or low confidence, using fallback methods")
                        # Fallback to traditional methods
                        text = self._fallback_text_correction(text)
                finally:
                    loop.close()
            except Exception as e:
                logger.warning(f"AI text correction failed: {e}, using fallback methods")
                # Fallback to traditional methods
                text = self._fallback_text_correction(text)
        else:
            # Use traditional correction methods
            text = self._fallback_text_correction(text)
        
        # Remove excessive line breaks
        text = re.sub(r'\n\s*\n\s*\n', '\n\n', text)
        
        return text.strip()
    
    def _fallback_text_correction(self, text: str) -> str:
        """Fallback text correction using traditional methods"""
        # Keep only neutral normalization without domain-specific heuristics
        text = self._fix_arabic_text_direction(text)
        return text
    
    def _detect_language(self, text: str) -> str:
        """Detect the primary language of the text"""
        try:
            from langdetect import detect
            return detect(text)
        except:
            # Fallback: simple heuristic based on character ranges
            arabic_chars = len(re.findall(r'[\u0600-\u06FF\u0750-\u077F\u08A0-\u08FF\uFB50-\uFDFF\uFE70-\uFEFF]', text))
            total_chars = len(re.findall(r'[a-zA-Z\u0600-\u06FF]', text))
            
            if total_chars > 0 and arabic_chars / total_chars > 0.3:
                return "ar"
            else:
                return "en"
    
    def _clean_legal_text(self, text: str) -> str:
        """Clean legal text - removed static fixes for general use"""
        if not text:
            return text
        
        # Only basic normalization - no domain-specific fixes
        text = re.sub(r'\s+', ' ', text)
        return text
    
    def _fix_common_reversed_arabic(self, text: str) -> str:
        """Fix common reversed Arabic patterns - removed static fixes for general use"""
        if not text:
            return text
        
        # Only basic normalization - no domain-specific fixes
        return text
    
    def _fix_arabic_text_direction(self, text: str) -> str:
        """Fix Arabic text direction issues"""
        if not text:
            return text
        
        # Check if text contains Arabic characters
        arabic_chars = re.findall(r'[\u0600-\u06FF\u0750-\u077F\u08A0-\u08FF\uFB50-\uFDFF\uFE70-\uFEFF]', text)
        if not arabic_chars:
            return text
        
        # Split text into lines
        lines = text.split('\n')
        fixed_lines = []
        
        for line in lines:
            # Fix Arabic text in each line
            fixed_line = self._fix_arabic_line(line)
            fixed_lines.append(fixed_line)
        
        return '\n'.join(fixed_lines)
    
    def _fix_arabic_line(self, line: str) -> str:
        """Fix Arabic text direction in a single line"""
        if not line:
            return line
        
        # Check if line contains Arabic characters
        arabic_chars = re.findall(r'[\u0600-\u06FF\u0750-\u077F\u08A0-\u08FF\uFB50-\uFDFF\uFE70-\uFEFF]', line)
        if not arabic_chars:
            return line
        
        # Split line into words
        words = line.split()
        fixed_words = []
        
        for word in words:
            # Check if word contains Arabic characters
            if re.search(r'[\u0600-\u06FF\u0750-\u077F\u08A0-\u08FF\uFB50-\uFDFF\uFE70-\uFEFF]', word):
                # Fix Arabic word direction
                fixed_word = self._fix_arabic_word(word)
                fixed_words.append(fixed_word)
            else:
                fixed_words.append(word)
        
        return ' '.join(fixed_words)
    
    def _fix_arabic_word(self, word: str) -> str:
        """Fix Arabic word direction"""
        if not word:
            return word
        
        # Check if word is already correctly oriented
        arabic_chars = re.findall(r'[\u0600-\u06FF\u0750-\u077F\u08A0-\u08FF\uFB50-\uFDFF\uFE70-\uFEFF]', word)
        if not arabic_chars:
            return word
        
        # Check if the word is likely reversed by analyzing character patterns
        if self._is_arabic_word_reversed(word):
            # The word is already reversed, so we need to reverse it back to correct it
            try:
                corrected_word = word[::-1]
                # Validate that the corrected word makes sense
                if self._is_valid_arabic_word(corrected_word):
                    logger.info(f"Fixed reversed Arabic word: '{word}' -> '{corrected_word}'")
                    return corrected_word
            except Exception as e:
                logger.warning(f"Failed to correct Arabic word '{word}': {e}")
        
        return word
    
    def _is_arabic_word_reversed(self, word: str) -> bool:
        """Check if an Arabic word is likely reversed"""
        if not word:
            return False
        
        # Count Arabic characters
        arabic_chars = re.findall(r'[\u0600-\u06FF\u0750-\u077F\u08A0-\u08FF\uFB50-\uFDFF\uFE70-\uFEFF]', word)
        if len(arabic_chars) < 2:
            return False
        
        # Check for common reversed Arabic patterns
        reversed_patterns = [
            # Words that end with Arabic but start with non-Arabic
            r'^[^\u0600-\u06FF\u0750-\u077F\u08A0-\u08FF\uFB50-\uFDFF\uFE70-\uFEFF]+[\u0600-\u06FF\u0750-\u077F\u08A0-\u08FF\uFB50-\uFDFF\uFE70-\uFEFF]+$',
            # Words with mixed direction that look reversed
            r'[a-zA-Z0-9][\u0600-\u06FF\u0750-\u077F\u08A0-\u08FF\uFB50-\uFDFF\uFE70-\uFEFF]+[a-zA-Z0-9]',
            # Words that start with non-Arabic characters but contain Arabic
            r'^[^\u0600-\u06FF\u0750-\u077F\u08A0-\u08FF\uFB50-\uFDFF\uFE70-\uFEFF][\u0600-\u06FF\u0750-\u077F\u08A0-\u08FF\uFB50-\uFDFF\uFE70-\uFEFF]+$'
        ]
        
        for pattern in reversed_patterns:
            if re.search(pattern, word):
                return True
        
        # Check if the word looks like it's been reversed by checking character order
        # Arabic text should generally start with Arabic characters
        if not re.match(r'^[\u0600-\u06FF\u0750-\u077F\u08A0-\u08FF\uFB50-\uFDFF\uFE70-\uFEFF]', word):
            # If it doesn't start with Arabic but contains Arabic, it might be reversed
            if re.search(r'[\u0600-\u06FF\u0750-\u077F\u08A0-\u08FF\uFB50-\uFDFF\uFE70-\uFEFF]', word):
                return True
        
        return False
    
    def _is_valid_arabic_word(self, word: str) -> bool:
        """Check if a word is a valid Arabic word"""
        if not word:
            return False
        
        # Check if word starts with Arabic character
        if not re.match(r'^[\u0600-\u06FF\u0750-\u077F\u08A0-\u08FF\uFB50-\uFDFF\uFE70-\uFEFF]', word):
            return False
        
        # Check if word contains mostly Arabic characters
        arabic_chars = re.findall(r'[\u0600-\u06FF\u0750-\u077F\u08A0-\u08FF\uFB50-\uFDFF\uFE70-\uFEFF]', word)
        total_chars = len(word)
        
        # At least 70% should be Arabic characters
        if len(arabic_chars) / total_chars < 0.7:
            return False
        
        return True
    
    def _json_to_text(self, data: Any, indent: int = 0) -> str:
        """Convert JSON data to readable text"""
        if isinstance(data, dict):
            text_parts = []
            for key, value in data.items():
                if isinstance(value, (dict, list)):
                    text_parts.append(f"{key}:")
                    text_parts.append(self._json_to_text(value, indent + 1))
                else:
                    text_parts.append(f"{key}: {value}")
            return '\n'.join(text_parts)
        
        elif isinstance(data, list):
            text_parts = []
            for i, item in enumerate(data):
                text_parts.append(f"Item {i + 1}:")
                text_parts.append(self._json_to_text(item, indent + 1))
            return '\n'.join(text_parts)
        
        else:
            return str(data)
    
    def _get_json_structure(self, data: Any) -> Dict:
        """Get JSON structure information"""
        if isinstance(data, dict):
            return {
                'type': 'object',
                'keys': list(data.keys()),
                'size': len(data)
            }
        elif isinstance(data, list):
            return {
                'type': 'array',
                'length': len(data),
                'item_types': list(set(type(item).__name__ for item in data))
            }
        else:
            return {'type': type(data).__name__}
    
    def _xml_to_text(self, element: ET.Element) -> str:
        """Convert XML element to readable text"""
        text_parts = []
        
        # Add element tag and text
        if element.text and element.text.strip():
            text_parts.append(element.text.strip())
        
        # Process child elements
        for child in element:
            child_text = self._xml_to_text(child)
            if child_text:
                text_parts.append(child_text)
        
        # Add tail text
        if element.tail and element.tail.strip():
            text_parts.append(element.tail.strip())
        
        return '\n'.join(text_parts)
    
    def get_supported_formats(self) -> List[str]:
        """Get list of supported file formats"""
        return list(self.supported_formats.keys())
    
    def get_language_support(self) -> Dict[str, str]:
        """Get supported languages"""
        return self.language_mapping.copy()
