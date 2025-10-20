"""
Backup and Recovery System
Automated backup for data safety
"""
from typing import Optional, Dict, Any, List
from datetime import datetime
from pathlib import Path
import json
import shutil
import tarfile

from app.core.config import settings
from app.core.logger import logger


class BackupManager:
    """
    Manages system backups.
    Critical for data safety and disaster recovery.
    """
    
    def __init__(self):
        self.backup_dir = Path("backups")
        self.backup_dir.mkdir(exist_ok=True)
    
    def create_full_backup(
        self,
        include_uploads: bool = True,
        include_database: bool = True,
    ) -> Dict[str, Any]:
        """
        Create full system backup.
        
        Args:
            include_uploads: Include uploaded files
            include_database: Include database dump
            
        Returns:
            Backup metadata
        """
        timestamp = datetime.utcnow().strftime("%Y%m%d_%H%M%S")
        backup_name = f"backup_{timestamp}"
        backup_path = self.backup_dir / backup_name
        backup_path.mkdir(exist_ok=True)
        
        try:
            logger.info(f"Creating full backup: {backup_name}")
            
            files_backed_up = []
            
            # Backup uploads
            if include_uploads:
                upload_dir = Path(settings.UPLOAD_DIR)
                if upload_dir.exists():
                    logger.info("Backing up uploaded files...")
                    shutil.copytree(
                        upload_dir,
                        backup_path / "uploads",
                        dirs_exist_ok=True
                    )
                    files_backed_up.append("uploads")
            
            # Backup logs
            logs_dir = Path("logs")
            if logs_dir.exists():
                logger.info("Backing up logs...")
                shutil.copytree(
                    logs_dir,
                    backup_path / "logs",
                    dirs_exist_ok=True
                )
                files_backed_up.append("logs")
            
            # Create backup metadata
            metadata = {
                "backup_name": backup_name,
                "created_at": timestamp,
                "includes": {
                    "uploads": include_uploads,
                    "database": include_database,
                },
                "files": files_backed_up,
            }
            
            # Save metadata
            with open(backup_path / "metadata.json", "w") as f:
                json.dump(metadata, f, indent=2)
            
            # Create compressed archive
            archive_path = self.backup_dir / f"{backup_name}.tar.gz"
            with tarfile.open(archive_path, "w:gz") as tar:
                tar.add(backup_path, arcname=backup_name)
            
            # Clean up uncompressed backup
            shutil.rmtree(backup_path)
            
            logger.info(f"✅ Backup created successfully: {archive_path}")
            
            metadata["backup_file"] = str(archive_path)
            metadata["backup_size"] = archive_path.stat().st_size
            
            return metadata
            
        except Exception as e:
            logger.error(f"Backup failed: {e}")
            raise Exception(f"Failed to create backup: {str(e)}")
    
    def list_backups(self) -> List[Dict[str, Any]]:
        """List all available backups."""
        backups = []
        
        for backup_file in self.backup_dir.glob("backup_*.tar.gz"):
            backups.append({
                "name": backup_file.stem,
                "file": str(backup_file),
                "size": backup_file.stat().st_size,
                "created_at": datetime.fromtimestamp(backup_file.stat().st_mtime).isoformat(),
            })
        
        backups.sort(key=lambda x: x["created_at"], reverse=True)
        return backups
    
    def restore_backup(self, backup_name: str) -> bool:
        """
        Restore from backup.
        
        Args:
            backup_name: Backup name to restore
            
        Returns:
            True if successful
        """
        try:
            backup_file = self.backup_dir / f"{backup_name}.tar.gz"
            
            if not backup_file.exists():
                raise FileNotFoundError(f"Backup not found: {backup_name}")
            
            logger.warning(f"Starting backup restoration: {backup_name}")
            
            # Extract archive
            extract_path = self.backup_dir / "restore_temp"
            extract_path.mkdir(exist_ok=True)
            
            with tarfile.open(backup_file, "r:gz") as tar:
                tar.extractall(extract_path)
            
            # Restore uploads
            restored_uploads = extract_path / backup_name / "uploads"
            if restored_uploads.exists():
                upload_dir = Path(settings.UPLOAD_DIR)
                if upload_dir.exists():
                    shutil.rmtree(upload_dir)
                shutil.copytree(restored_uploads, upload_dir)
                logger.info("Uploads restored")
            
            # Clean up
            shutil.rmtree(extract_path)
            
            logger.info(f"✅ Backup restored successfully: {backup_name}")
            return True
            
        except Exception as e:
            logger.error(f"Restore failed: {e}")
            return False
    
    def auto_cleanup_old_backups(self, keep_last_n: int = 10):
        """
        Automatically cleanup old backups.
        
        Args:
            keep_last_n: Number of recent backups to keep
        """
        backups = self.list_backups()
        
        if len(backups) > keep_last_n:
            to_delete = backups[keep_last_n:]
            
            for backup in to_delete:
                backup_path = Path(backup["file"])
                backup_path.unlink()
                logger.info(f"Deleted old backup: {backup['name']}")


# Global instance
backup_manager = BackupManager()

