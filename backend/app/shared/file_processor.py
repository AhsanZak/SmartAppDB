"""
File Processing Utilities
معالجة الملفات والمستندات - نظام شامل ومتقدم
"""

from typing import Optional, Dict, Any
from pathlib import Path
import mimetypes
import logging

# Import the advanced file processor
from .advanced_file_processor import AdvancedFileProcessor

logger = logging.getLogger(__name__)

# Initialize the advanced processor
advanced_processor = AdvancedFileProcessor()

def get_file_type(file_path: str) -> str:
    """Get file type from file path"""
    return mimetypes.guess_type(file_path)[0] or "application/octet-stream"

def extract_text_from_file(file_path: str, file_content: bytes = None) -> Dict[str, Any]:
    """
    Extract text from any supported file format
    استخراج النص من أي صيغة ملف مدعومة
    
    Args:
        file_path: Path to the file
        file_content: Optional file content as bytes
        
    Returns:
        Dictionary containing extracted text and metadata
    """
    try:
        logger.info(f"Processing file: {file_path}")
        
        # Use the advanced processor
        result = advanced_processor.process_file(file_path, file_content)
        
        if result.get('success', False):
            logger.info(f"Successfully processed file: {file_path}")
            return {
                'success': True,
                'text': result.get('text', ''),
                'metadata': result.get('metadata', {}),
                'file_type': result.get('file_extension', ''),
                'detected_language': result.get('detected_language', 'en'),
                'language_name': result.get('language_name', 'English')
            }
        else:
            logger.error(f"Failed to process file: {file_path} - {result.get('error', 'Unknown error')}")
            return {
                'success': False,
                'text': '',
                'metadata': {},
                'file_type': Path(file_path).suffix.lower(),
                'error': result.get('error', 'Unknown error')
            }
            
    except Exception as e:
        logger.error(f"Error processing file {file_path}: {e}")
        return {
            'success': False,
            'text': '',
            'metadata': {},
            'file_type': Path(file_path).suffix.lower(),
            'error': str(e)
        }

def extract_text_from_pdf(file_path: str, file_content: bytes = None) -> Dict[str, Any]:
    """
    Extract text from PDF files with OCR fallback
    استخراج النص من ملفات PDF مع OCR كبديل
    """
    return extract_text_from_file(file_path, file_content)

def extract_text_from_scanned_pdf(file_path: str, file_content: bytes = None) -> Dict[str, Any]:
    """
    Extract text from scanned PDF files using OCR
    استخراج النص من ملفات PDF الممسوحة باستخدام OCR
    """
    return extract_text_from_file(file_path, file_content)

def extract_text_from_docx(file_path: str, file_content: bytes = None) -> Dict[str, Any]:
    """
    Extract text from DOCX files
    استخراج النص من ملفات DOCX
    """
    return extract_text_from_file(file_path, file_content)

def extract_text_from_txt(file_path: str, file_content: bytes = None) -> Dict[str, Any]:
    """
    Extract text from text files
    استخراج النص من ملفات النص
    """
    return extract_text_from_file(file_path, file_content)

def get_supported_formats() -> list:
    """
    Get list of supported file formats
    الحصول على قائمة صيغ الملفات المدعومة
    """
    return advanced_processor.get_supported_formats()

def get_language_support() -> Dict[str, str]:
    """
    Get supported languages
    الحصول على اللغات المدعومة
    """
    return advanced_processor.get_language_support()

def validate_file(file_path: str, max_size_mb: int = 100) -> Dict[str, Any]:
    """
    Validate file before processing
    التحقق من صحة الملف قبل المعالجة
    """
    try:
        file_path = Path(file_path)
        
        # Check if file exists
        if not file_path.exists():
            return {
                'valid': False,
                'error': 'File does not exist'
            }
        
        # Check file size
        file_size_mb = file_path.stat().st_size / (1024 * 1024)
        if file_size_mb > max_size_mb:
            return {
                'valid': False,
                'error': f'File too large: {file_size_mb:.2f}MB (max: {max_size_mb}MB)'
            }
        
        # Check file extension
        file_extension = file_path.suffix.lower()
        supported_formats = get_supported_formats()
        
        if file_extension not in supported_formats:
            return {
                'valid': False,
                'error': f'Unsupported file format: {file_extension}'
            }
        
        return {
            'valid': True,
            'file_size_mb': file_size_mb,
            'file_extension': file_extension,
            'supported': True
        }
        
    except Exception as e:
        return {
            'valid': False,
            'error': str(e)
        }

def get_file_info(file_path: str) -> Dict[str, Any]:
    """
    Get comprehensive file information
    الحصول على معلومات شاملة عن الملف
    """
    try:
        file_path = Path(file_path)
        
        # Basic file info
        stat = file_path.stat()
        
        # File type
        mime_type = get_file_type(str(file_path))
        
        # Validation
        validation = validate_file(str(file_path))
        
        return {
            'file_name': file_path.name,
            'file_size': stat.st_size,
            'file_size_mb': stat.st_size / (1024 * 1024),
            'file_extension': file_path.suffix.lower(),
            'mime_type': mime_type,
            'created_at': stat.st_ctime,
            'modified_at': stat.st_mtime,
            'is_valid': validation.get('valid', False),
            'validation_error': validation.get('error'),
            'supported_formats': get_supported_formats(),
            'supported_languages': get_language_support()
        }
        
    except Exception as e:
        return {
            'error': str(e),
            'file_name': str(file_path)
        }