"""
Auto Installer for Essential Embedding Models
تثبيت تلقائي للنماذج الأساسية
"""

import asyncio
import logging
from typing import List
from sqlalchemy.orm import Session

from .service import EmbeddingModelService
from .models import EmbeddingModel
from app.core.database import get_db

logger = logging.getLogger(__name__)

class AutoModelInstaller:
    """Auto installer for essential embedding models"""
    
    @staticmethod
    async def install_essential_models(db: Session) -> dict:
        """
        Install all essential models automatically
        تثبيت جميع النماذج الأساسية تلقائياً
        """
        try:
            installed_count = 0
            skipped_count = 0
            error_count = 0
            errors = []

            logger.info("🚀 Starting automatic installation of essential embedding models...")

            for model_data in EmbeddingModelService.RECOMMENDED_MODELS:
                try:
                    # Check if model already exists
                    existing_models = db.query(EmbeddingModel).filter(
                        EmbeddingModel.name == model_data.name
                    ).all()

                    if existing_models:
                        logger.info(f"⏭️ Model {model_data.name} already exists, skipping...")
                        skipped_count += 1
                        continue

                    # Create the model
                    await EmbeddingModelService.create_embedding_model(db, model_data)
                    installed_count += 1
                    logger.info(f"✅ Successfully installed: {model_data.display_name}")

                except Exception as e:
                    error_count += 1
                    error_msg = f"Failed to install {model_data.name}: {str(e)}"
                    errors.append(error_msg)
                    logger.error(f"❌ {error_msg}")

            result = {
                "success": True,
                "installed_count": installed_count,
                "skipped_count": skipped_count,
                "error_count": error_count,
                "errors": errors,
                "message": f"Installation completed: {installed_count} installed, {skipped_count} skipped, {error_count} errors"
            }

            logger.info(f"🎉 Auto-installation completed: {result['message']}")
            return result

        except Exception as e:
            logger.error(f"❌ Auto-installation failed: {e}")
            return {
                "success": False,
                "installed_count": 0,
                "skipped_count": 0,
                "error_count": 1,
                "errors": [str(e)],
                "message": f"Auto-installation failed: {str(e)}"
            }

    @staticmethod
    async def check_and_install_missing_models(db: Session) -> dict:
        """
        Check for missing essential models and install them
        فحص النماذج المفقودة وتثبيتها
        """
        try:
            # Get all installed models
            installed_models = db.query(EmbeddingModel).all()
            installed_names = {model.name for model in installed_models}

            # Check which essential models are missing
            missing_models = []
            for model_data in EmbeddingModelService.RECOMMENDED_MODELS:
                if model_data.name not in installed_names:
                    missing_models.append(model_data)

            if not missing_models:
                return {
                    "success": True,
                    "message": "All essential models are already installed",
                    "missing_count": 0,
                    "installed_count": 0
                }

            logger.info(f"🔍 Found {len(missing_models)} missing essential models, installing...")

            # Install missing models
            installed_count = 0
            for model_data in missing_models:
                try:
                    await EmbeddingModelService.create_embedding_model(db, model_data)
                    installed_count += 1
                    logger.info(f"✅ Installed missing model: {model_data.display_name}")
                except Exception as e:
                    logger.error(f"❌ Failed to install {model_data.name}: {e}")

            return {
                "success": True,
                "message": f"Installed {installed_count} missing essential models",
                "missing_count": len(missing_models),
                "installed_count": installed_count
            }

        except Exception as e:
            logger.error(f"❌ Error checking missing models: {e}")
            return {
                "success": False,
                "message": f"Error checking missing models: {str(e)}",
                "missing_count": 0,
                "installed_count": 0
            }

    @staticmethod
    def get_installation_status(db: Session) -> dict:
        """
        Get current installation status of essential models
        الحصول على حالة تثبيت النماذج الأساسية
        """
        try:
            installed_models = db.query(EmbeddingModel).all()
            installed_names = {model.name for model in installed_models}

            status = {
                "total_essential_models": len(EmbeddingModelService.RECOMMENDED_MODELS),
                "installed_essential_models": 0,
                "missing_essential_models": 0,
                "models_status": []
            }

            for model_data in EmbeddingModelService.RECOMMENDED_MODELS:
                is_installed = model_data.name in installed_names
                status["models_status"].append({
                    "name": model_data.name,
                    "display_name": model_data.display_name,
                    "is_installed": is_installed,
                    "model_type": model_data.model_type
                })

                if is_installed:
                    status["installed_essential_models"] += 1
                else:
                    status["missing_essential_models"] += 1

            return status

        except Exception as e:
            logger.error(f"❌ Error getting installation status: {e}")
            return {
                "total_essential_models": len(EmbeddingModelService.RECOMMENDED_MODELS),
                "installed_essential_models": 0,
                "missing_essential_models": len(EmbeddingModelService.RECOMMENDED_MODELS),
                "models_status": [],
                "error": str(e)
            }

# Global instance
auto_installer = AutoModelInstaller()
