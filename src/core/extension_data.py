"""
Extension data handling for VSCode Extension Resetter.
"""

import shutil
import sqlite3
from pathlib import Path

from .utils import (
    get_vscode_path,
    get_extensions_path,
    get_extension_list,
    backup_file,
    restore_file,
    logger,
)


def get_extension_storage_path(extension_id):
    """
    Get the path to an extension's storage directory.

    Args:
        extension_id (str): Extension ID (publisher.name)

    Returns:
        Path: Path to the extension's storage directory
    """
    extensions_path = get_extensions_path()
    return extensions_path / extension_id


def backup_extension_data(extension_id, backup_id=None):
    """
    Backup an extension's data.

    Args:
        extension_id (str): Extension ID (publisher.name)
        backup_id (str, optional): Backup ID. If None, a new ID will be created.

    Returns:
        tuple: (backup_id, success)
    """
    from .utils import create_backup_id, get_backup_dir

    if backup_id is None:
        backup_id = create_backup_id()

    extension_path = get_extension_storage_path(extension_id)
    if not extension_path.exists():
        logger.warning(
            f"Extension storage for {extension_id} not found at {extension_path}"
        )
        return backup_id, False

    backup_dir = get_backup_dir() / backup_id / "extensions" / extension_id
    backup_dir.mkdir(exist_ok=True, parents=True)

    try:
        # Copy all files from extension storage to backup
        for item in extension_path.glob("**/*"):
            if item.is_file():
                rel_path = item.relative_to(extension_path)
                backup_item = backup_dir / rel_path
                backup_item.parent.mkdir(exist_ok=True, parents=True)
                shutil.copy2(str(item), str(backup_item))

        logger.info(f"Backed up extension data for {extension_id} to {backup_dir}")
        return backup_id, True
    except Exception as e:
        logger.error(f"Failed to backup extension data for {extension_id}: {e}")
        return backup_id, False


def reset_extension_data(extension_id, backup=True):
    """
    Reset an extension's data.

    Args:
        extension_id (str): Extension ID (publisher.name)
        backup (bool): Whether to create a backup before resetting

    Returns:
        tuple: (success, backup_id)
    """
    extension_path = get_extension_storage_path(extension_id)
    backup_id = None

    # Create backup if requested
    if backup and extension_path.exists():
        backup_id, _ = backup_extension_data(extension_id)

    try:
        # Remove extension storage directory
        if extension_path.exists():
            shutil.rmtree(str(extension_path))
            logger.info(f"Removed extension data for {extension_id}")

        # Also check for extension state in SQLite database
        reset_extension_state_in_db(extension_id)

        return True, backup_id
    except Exception as e:
        logger.error(f"Failed to reset extension data for {extension_id}: {e}")
        return False, backup_id


def reset_extension_state_in_db(extension_id):
    """
    Reset an extension's state in the VSCode SQLite database.

    Args:
        extension_id (str): Extension ID (publisher.name)

    Returns:
        bool: True if reset was successful, False otherwise
    """
    db_path = get_vscode_path() / "User" / "globalStorage" / "state.vscdb"
    if not db_path.exists():
        logger.warning(f"VSCode state database not found at {db_path}")
        return False

    conn = None
    try:
        # Backup the database first
        backup_file(db_path)

        # Connect to the database
        conn = sqlite3.connect(str(db_path))
        cursor = conn.cursor()

        # Find and delete extension-related entries
        cursor.execute(
            "SELECT key FROM ItemTable WHERE key LIKE ?", (f"%{extension_id}%",)
        )
        keys = cursor.fetchall()

        if keys:
            for key in keys:
                cursor.execute("DELETE FROM ItemTable WHERE key = ?", (key[0],))

            conn.commit()
            logger.info(
                f"Removed {len(keys)} entries for {extension_id} from state database"
            )
        else:
            logger.info(f"No entries found for {extension_id} in state database")

        return True
    except Exception as e:
        logger.error(
            f"Failed to reset extension state in database for {extension_id}: {e}"
        )
        return False
    finally:
        if conn is not None:
            try:
                conn.close()
            except Exception:
                pass


def restore_extension_data(extension_id, backup_id):
    """
    Restore an extension's data from a backup.

    Args:
        extension_id (str): Extension ID (publisher.name)
        backup_id (str): Backup ID to restore from

    Returns:
        bool: True if restore was successful, False otherwise
    """
    from .utils import get_backup_dir

    extension_path = get_extension_storage_path(extension_id)
    backup_dir = get_backup_dir() / backup_id / "extensions" / extension_id

    if not backup_dir.exists():
        logger.error(f"Backup directory {backup_dir} does not exist")
        return False

    try:
        # Remove existing extension data
        if extension_path.exists():
            shutil.rmtree(str(extension_path))

        # Create extension directory
        extension_path.mkdir(exist_ok=True, parents=True)

        # Copy all files from backup to extension storage
        for item in backup_dir.glob("**/*"):
            if item.is_file():
                rel_path = item.relative_to(backup_dir)
                restore_item = extension_path / rel_path
                restore_item.parent.mkdir(exist_ok=True, parents=True)
                shutil.copy2(str(item), str(restore_item))

        logger.info(f"Restored extension data for {extension_id} from {backup_dir}")
        return True
    except Exception as e:
        logger.error(f"Failed to restore extension data for {extension_id}: {e}")
        return False


def _get_possible_storage_paths():
    """
    Get a list of possible extension storage paths.

    Returns:
        list: List of possible storage paths
    """
    # Try standard and insiders paths
    possible_paths = [
        get_extensions_path(),  # Standard globalStorage
        get_vscode_path() / "User" / "workspaceStorage",  # Standard workspaceStorage
        get_vscode_path(use_insiders=True)
        / "User"
        / "globalStorage",  # Insiders globalStorage
        get_vscode_path(use_insiders=True)
        / "User"
        / "workspaceStorage",  # Insiders workspaceStorage
    ]

    return possible_paths


def is_trial_extension(extension_id):
    """
    Check if an extension appears to be a trial/subscription extension.

    Args:
        extension_id (str): Extension ID (publisher.name)

    Returns:
        tuple: (is_trial, reason) where is_trial is bool and reason is str
    """
    try:
        # Check package.json for pricing information
        extensions = get_extension_list()
        for ext in extensions:
            if ext.get("id") == extension_id:
                package_path = ext.get("path")
                if package_path:
                    package_json = Path(package_path) / "package.json"
                    if package_json.exists():
                        import json

                        with open(package_json, "r", encoding="utf-8") as f:
                            data = json.load(f)
                            if data.get("pricing") == "Trial":
                                return True, "Marked as Trial in package.json"

        # Check extension storage for trial/license patterns
        extension_path = get_extension_storage_path(extension_id)
        if extension_path.exists():
            # Look for common trial/license files
            trial_indicators = [
                "license",
                "trial",
                "subscription",
                "auth",
                "token",
                "activation",
                "key",
                "premium",
                "pro",
            ]

            for file_path in extension_path.rglob("*"):
                if file_path.is_file():
                    try:
                        # Check filename for trial indicators
                        filename = file_path.name.lower()
                        if any(indicator in filename for indicator in trial_indicators):
                            return True, f"Found trial-related file: {filename}"

                        # Check file content for trial patterns (JSON files)
                        if file_path.suffix.lower() == ".json":
                            with open(file_path, "r", encoding="utf-8") as f:
                                content = f.read().lower()
                                if any(
                                    indicator in content
                                    for indicator in trial_indicators
                                ):
                                    return True, f"Found trial data in: {filename}"
                    except Exception:
                        continue

        # Check state database for trial-related keys
        db_path = get_vscode_path() / "User" / "globalStorage" / "state.vscdb"
        if db_path.exists():
            import sqlite3

            conn = None
            try:
                conn = sqlite3.connect(str(db_path))
                cursor = conn.cursor()
                cursor.execute(
                    "SELECT key FROM ItemTable WHERE key LIKE ?", (f"%{extension_id}%",)
                )
                keys = cursor.fetchall()

                for key_row in keys:
                    key = key_row[0].lower()
                    if any(indicator in key for indicator in trial_indicators):
                        return True, f"Found trial key in state DB: {key_row[0]}"
            except Exception:
                pass
            finally:
                if conn is not None:
                    try:
                        conn.close()
                    except Exception:
                        pass

        return False, "No trial indicators found"

    except Exception as e:
        logger.warning(f"Error checking if {extension_id} is trial extension: {e}")
        return False, f"Error: {e}"


def list_trial_extensions():
    """
    List all extensions that appear to be trial/subscription extensions.

    Returns:
        list: List of extension IDs that are likely trials
    """
    trial_extensions = []
    extensions_with_data = list_extension_data()

    for ext_id in extensions_with_data:
        is_trial, reason = is_trial_extension(ext_id)
        if is_trial:
            trial_extensions.append((ext_id, reason))

    return trial_extensions


def clean_trial_data(extension_id, backup=True):
    """
    Clean trial/license data for a specific extension more thoroughly.

    Args:
        extension_id (str): Extension ID (publisher.name)
        backup (bool): Whether to create a backup before cleaning

    Returns:
        tuple: (success, backup_id)
    """
    backup_id = None

    # Standard extension data reset
    success, backup_id = reset_extension_data(extension_id, backup)

    if not success:
        return False, backup_id

    # Additional trial-specific cleaning
    try:
        # Clean trial-related keys from storage.json
        storage_json_path = (
            get_vscode_path() / "User" / "globalStorage" / "storage.json"
        )
        if storage_json_path.exists():
            backup_result = backup_file(storage_json_path)
            if backup_result[1] is not None:
                import json

                with open(storage_json_path, "r", encoding="utf-8") as f:
                    data = json.load(f)

                # Remove trial-related keys
                trial_keys = []
                for key in data.keys():
                    key_lower = key.lower()
                    if extension_id.lower() in key_lower and any(
                        term in key_lower
                        for term in [
                            "trial",
                            "license",
                            "auth",
                            "token",
                            "premium",
                            "subscription",
                        ]
                    ):
                        trial_keys.append(key)

                for key in trial_keys:
                    del data[key]
                    logger.info(f"Removed trial key from storage.json: {key}")

                with open(storage_json_path, "w", encoding="utf-8") as f:
                    json.dump(data, f, indent=2)

        # Clean authentication tokens from secrets storage if available
        # This is extension-specific and may require additional platform-specific handling
        _clean_extension_auth_tokens(extension_id)

        logger.info(f"Enhanced trial data cleaning completed for {extension_id}")
        return True, backup_id

    except Exception as e:
        logger.error(f"Error during enhanced trial cleaning for {extension_id}: {e}")
        return False, backup_id


def _clean_extension_auth_tokens(extension_id):
    """
    Clean authentication tokens and cached credentials for an extension.

    Args:
        extension_id (str): Extension ID (publisher.name)
    """
    try:
        # Clean from VS Code secrets storage (if accessible)
        secrets_path = get_vscode_path() / "User" / "globalStorage" / "secrets.json"
        if secrets_path.exists():
            backup_file(secrets_path)
            import json

            with open(secrets_path, "r", encoding="utf-8") as f:
                secrets = json.load(f)

            # Remove extension-related secrets
            keys_to_remove = [
                k for k in secrets.keys() if extension_id.lower() in k.lower()
            ]
            for key in keys_to_remove:
                del secrets[key]
                logger.info(f"Removed secret key: {key}")

            with open(secrets_path, "w", encoding="utf-8") as f:
                json.dump(secrets, f, indent=2)

    except Exception as e:
        logger.warning(f"Could not clean auth tokens for {extension_id}: {e}")


def list_extension_data():
    """
    List all extensions with data in the global storage.

    Returns:
        list: List of extension IDs with data
    """
    extension_dirs = []

    # Try each path
    for path in _get_possible_storage_paths():
        if path.exists():
            logger.info(f"Found extension data directory at {path}")
            extension_dirs.extend([d.name for d in path.iterdir() if d.is_dir()])

    if not extension_dirs:
        logger.warning("No extension data found in any of the possible directories.")

    # Deduplicate while preserving order
    seen = set()
    unique_dirs = []
    for d in extension_dirs:
        if d not in seen:
            seen.add(d)
            unique_dirs.append(d)

    return unique_dirs
