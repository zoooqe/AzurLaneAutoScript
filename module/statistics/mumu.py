import datetime
import os

from module.base.utils import save_image
from module.logger import logger

# MuMu shared folder, can be changed in MuMu settings.
MUMU_SHARED_FOLDER = r'E:\Program Files (x86)\MuMuShare'


def get_mumu_screenshots_folder(shared_folder=None):
    """
    Get MuMu shared folder Screenshots path.

    MuMu saves its own screenshots to:
        <MuMu shared folder>/Screenshots/MuMu-yyyyMMdd-hhmmss-zzz.png

    Args:
        shared_folder (str): Custom MuMu shared folder.

    Returns:
        str: Path of Screenshots folder, or None if MuMu shared folder not found.
    """
    candidates = []
    if shared_folder:
        candidates.append(shared_folder)
    candidates.append(MUMU_SHARED_FOLDER)
    candidates.append(os.path.join(os.path.expanduser('~'), 'Documents', 'MuMu共享文件夹'))

    for shared in candidates:
        if shared and os.path.isdir(shared):
            return os.path.join(shared, 'Screenshots')
    return None


def save_mumu_screenshot(image, shared_folder=None):
    """
    Save a copy of screenshot into MuMu shared folder, so that it can be
    viewed from MuMu file transfer and gallery.

    Filename follows MuMu screenshot naming: MuMu-yyyyMMdd-hhmmss-zzz.png

    Args:
        image (np.ndarray): Screenshot image.
        shared_folder (str): Custom MuMu shared folder.

    Returns:
        bool: If saved.
    """
    folder = get_mumu_screenshots_folder(shared_folder)
    if not folder:
        logger.warning('MuMu shared folder not found, skip saving screenshot copy')
        return False
    try:
        os.makedirs(folder, exist_ok=True)
        now = datetime.datetime.now()
        filename = f'MuMu-{now.strftime("%Y%m%d-%H%M%S")}-{now.microsecond // 1000:03d}.png'
        file = os.path.join(folder, filename)
        save_image(image, file)
        logger.info(f'Image save success, file: {file}')
        return True
    except Exception as e:
        logger.warning(f'Failed to save screenshot to MuMu shared folder: {e}')
        return False
