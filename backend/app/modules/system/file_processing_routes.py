"""
File Processing API Routes
API endpoints للمعالج المتقدم للملفات
"""

from fastapi import APIRouter, HTTPException, UploadFile, File, Form
from typing import List, Dict, Any
import tempfile
import os
from pathlib import Path

from app.shared.file_processor import (
    get_supported_formats,
    get_language_support,
    validate_file,
    get_file_info
)
from app.shared.advanced_file_processor import AdvancedFileProcessor
from app.core.logger import logger

router = APIRouter(prefix="/file-processing", tags=["File Processing"])

@router.get("/supported-formats")
async def get_supported_file_formats():
    """Get list of supported file formats"""
    try:
        formats = get_supported_formats()
        return {
            "success": True,
            "supported_formats": formats,
            "count": len(formats)
        }
    except Exception as e:
        logger.error(f"Error getting supported formats: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/supported-languages")
async def get_supported_languages():
    """Get list of supported languages"""
    try:
        languages = get_language_support()
        return {
            "success": True,
            "supported_languages": languages,
            "count": len(languages)
        }
    except Exception as e:
        logger.error(f"Error getting supported languages: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/extract-text")
async def extract_text_from_uploaded_file(
    file: UploadFile = File(...),
    include_metadata: bool = Form(True)
):
    """Extract text from uploaded file"""
    try:
        # Validate file
        if not file.filename:
            raise HTTPException(status_code=400, detail="No file provided")
        
        # Create temporary file
        with tempfile.NamedTemporaryFile(delete=False, suffix=Path(file.filename).suffix) as temp_file:
            content = await file.read()
            temp_file.write(content)
            temp_file_path = temp_file.name
        
        try:
            # Extract text
            processor = AdvancedFileProcessor()
            result = processor.process_file(temp_file_path, content)
            
            if not result.get('success', False):
                raise HTTPException(
                    status_code=400, 
                    detail=f"Failed to extract text: {result.get('error', 'Unknown error')}"
                )
            
            response = {
                "success": True,
                "file_name": file.filename,
                "text": result.get('text', ''),
                "file_type": result.get('file_type', ''),
                "detected_language": result.get('detected_language', 'en'),
                "language_name": result.get('language_name', 'English')
            }
            
            if include_metadata:
                response["metadata"] = result.get('metadata', {})
            
            return response
            
        finally:
            # Clean up temporary file
            if os.path.exists(temp_file_path):
                os.unlink(temp_file_path)
                
    except Exception as e:
        logger.error(f"Error extracting text from file: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/validate-file")
async def validate_uploaded_file(
    file: UploadFile = File(...),
    max_size_mb: int = Form(100)
):
    """Validate uploaded file"""
    try:
        if not file.filename:
            raise HTTPException(status_code=400, detail="No file provided")
        
        # Create temporary file
        with tempfile.NamedTemporaryFile(delete=False, suffix=Path(file.filename).suffix) as temp_file:
            content = await file.read()
            temp_file.write(content)
            temp_file_path = temp_file.name
        
        try:
            # Validate file
            validation_result = validate_file(temp_file_path, max_size_mb)
            
            return {
                "success": True,
                "file_name": file.filename,
                "validation": validation_result
            }
            
        finally:
            # Clean up temporary file
            if os.path.exists(temp_file_path):
                os.unlink(temp_file_path)
                
    except Exception as e:
        logger.error(f"Error validating file: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/file-info")
async def get_uploaded_file_info(
    file: UploadFile = File(...)
):
    """Get comprehensive file information"""
    try:
        if not file.filename:
            raise HTTPException(status_code=400, detail="No file provided")
        
        # Create temporary file
        with tempfile.NamedTemporaryFile(delete=False, suffix=Path(file.filename).suffix) as temp_file:
            content = await file.read()
            temp_file.write(content)
            temp_file_path = temp_file.name
        
        try:
            # Get file info
            file_info = get_file_info(temp_file_path)
            
            return {
                "success": True,
                "file_info": file_info
            }
            
        finally:
            # Clean up temporary file
            if os.path.exists(temp_file_path):
                os.unlink(temp_file_path)
                
    except Exception as e:
        logger.error(f"Error getting file info: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/batch-extract")
async def batch_extract_text(
    files: List[UploadFile] = File(...),
    include_metadata: bool = Form(True)
):
    """Extract text from multiple files"""
    try:
        if not files:
            raise HTTPException(status_code=400, detail="No files provided")
        
        if len(files) > 10:  # Limit batch size
            raise HTTPException(status_code=400, detail="Too many files (max: 10)")
        
        results = []
        temp_files = []
        
        try:
            for file in files:
                if not file.filename:
                    continue
                
                # Create temporary file
                temp_file = tempfile.NamedTemporaryFile(delete=False, suffix=Path(file.filename).suffix)
                content = await file.read()
                temp_file.write(content)
                temp_file.close()
                temp_files.append(temp_file.name)
                
                # Extract text
                processor = AdvancedFileProcessor()
                result = processor.process_file(temp_file.name, content)
                
                file_result = {
                    "file_name": file.filename,
                    "success": result.get('success', False),
                    "text": result.get('text', ''),
                    "file_type": result.get('file_type', ''),
                    "detected_language": result.get('detected_language', 'en'),
                    "language_name": result.get('language_name', 'English')
                }
                
                if include_metadata:
                    file_result["metadata"] = result.get('metadata', {})
                
                if not result.get('success', False):
                    file_result["error"] = result.get('error', 'Unknown error')
                
                results.append(file_result)
            
            return {
                "success": True,
                "results": results,
                "total_files": len(files),
                "successful_extractions": len([r for r in results if r.get('success', False)])
            }
            
        finally:
            # Clean up temporary files
            for temp_file in temp_files:
                if os.path.exists(temp_file):
                    os.unlink(temp_file)
                
    except Exception as e:
        logger.error(f"Error in batch extraction: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/health")
async def file_processing_health():
    """Health check for file processing service"""
    try:
        # Test basic functionality
        supported_formats = get_supported_formats()
        supported_languages = get_language_support()
        
        return {
            "status": "healthy",
            "supported_formats_count": len(supported_formats),
            "supported_languages_count": len(supported_languages),
            "service": "Advanced File Processing"
        }
        
    except Exception as e:
        logger.error(f"File processing health check failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))
