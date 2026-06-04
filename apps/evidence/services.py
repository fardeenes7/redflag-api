import logging
import os
import tempfile
from PIL import Image
from playwright.sync_api import sync_playwright, TimeoutError as PlaywrightTimeoutError

logger = logging.getLogger(__name__)

def capture_screenshot(url: str, output_path: str) -> dict:
    """
    Captures a desktop screenshot of the given URL using Playwright.
    """
    return _capture(url, output_path, viewport={'width': 1280, 'height': 720})

def capture_mobile_screenshot(url: str, output_path: str) -> dict:
    """
    Captures a mobile screenshot of the given URL using Playwright.
    """
    return _capture(url, output_path, viewport={'width': 375, 'height': 812})

def _capture(url: str, output_path: str, viewport: dict) -> dict:
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            context = browser.new_context(
                viewport=viewport,
                ignore_https_errors=True
            )
            page = context.new_page()
            
            try:
                page.goto(url, timeout=30000, wait_until='networkidle')
            except PlaywrightTimeoutError:
                logger.warning(f"Timeout while waiting for network idle on {url}. Taking screenshot anyway.")
            except Exception as e:
                logger.error(f"Error navigating to {url}: {e}")
                browser.close()
                return {}

            os.makedirs(os.path.dirname(output_path), exist_ok=True)
            
            with tempfile.NamedTemporaryFile(suffix='.png', delete=False) as tmp_file:
                tmp_path = tmp_file.name

            page.screenshot(path=tmp_path, full_page=True)
            browser.close()

            # Convert to WebP using Pillow
            with Image.open(tmp_path) as img:
                img.save(output_path, format="WEBP", quality=85)
            
            os.remove(tmp_path)

            if os.path.exists(output_path):
                file_size = os.path.getsize(output_path)
                return {
                    "path": output_path,
                    "width": viewport['width'],
                    "height": viewport['height'],
                    "file_size": file_size
                }
            return {}
            
    except Exception as e:
        logger.error(f"Failed to capture screenshot for {url}: {e}")
        return {}
