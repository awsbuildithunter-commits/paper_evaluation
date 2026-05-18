"""OCR provider abstraction for converting PDF/image pages to text.

Supports a mock provider for development and testing, with a clean interface
for plugging in real OCR APIs (AWS Textract, Azure Document Intelligence,
Google Document AI, or a custom HTTP endpoint).
"""

import os


class BaseOCRProvider:
    """Abstract base class for OCR providers."""

    def process_file(self, file_path):
        """Run OCR on a PDF or image file and return page-level results.

        Args:
            file_path: Path to the uploaded PDF or image file.

        Returns:
            List of dicts, each with: page_no, ocr_text, ocr_confidence,
            and optionally image_url.

        Raises:
            NotImplementedError: Subclasses must implement this method.
        """
        raise NotImplementedError

    @property
    def name(self):
        """Return the provider name for logging/debugging."""
        return self.__class__.__name__


class MockOCRProvider(BaseOCRProvider):
    """Mock provider that returns a fixed OCR result for testing.

    Returns a single page of hard-coded text so downstream modules
    (QA extraction, evaluation) can be developed without a real OCR API.
    """

    _DEFAULT_TEXT = (
        "Q1. Fill in the blank: Green plants make food using ____. [1 Mark]\\n"
        "Answer: sunlight\\n"
        "Q2. What is photosynthesis? [3 Marks]\\n"
        "Answer: Plants make food using sunlight.\\n"
        "Q3. True or False: Plants need sunlight to make food. [1 Mark]\\n"
        "Answer: True"
    )

    def process_file(self, file_path):
        return [
            {
                "page_no": 1,
                "ocr_text": self._DEFAULT_TEXT,
                "ocr_confidence": 0.89,
            }
        ]

    @property
    def name(self):
        return "mock"


class APIOCRProvider(BaseOCRProvider):
    """OCR provider that calls an external OCR API over HTTP.

    The API is expected to accept a file upload and return a JSON response
    with the following structure::

        {
            "pages": [
                {
                    "page_no": 1,
                    "ocr_text": "...",
                    "ocr_confidence": 0.92
                }
            ]
        }

    If the API returns ``image_url`` per page, it is passed through.
    """

    def __init__(self, api_url=None, api_key_env="OCR_API_KEY", timeout=120):
        self.api_url = api_url or ""
        self.api_key_env = api_key_env
        self.timeout = timeout

    def process_file(self, file_path):
        """Upload a file to the OCR API and return parsed page results.

        Args:
            file_path: Path to the PDF or image file.

        Returns:
            List of page dicts with page_no, ocr_text, ocr_confidence.

        Raises:
            RuntimeError: If the API key is missing or the request fails.
        """
        api_key = os.environ.get(self.api_key_env)
        if not api_key:
            raise RuntimeError(
                f"OCR API key not found in environment variable '{self.api_key_env}'. "
                "Set the variable or use the mock provider."
            )

        if not self.api_url:
            raise RuntimeError(
                "OCR API URL is not configured. "
                "Set 'ocr_api_url' in your evaluation config."
            )

        if not os.path.isfile(file_path):
            raise FileNotFoundError(f"Upload file not found: {file_path}")

        import requests  # noqa: E402 — deferred so the package is optional at import time

        headers = {"Authorization": f"Bearer {api_key}"}

        with open(file_path, "rb") as fh:
            files = {"file": (os.path.basename(file_path), fh)}
            response = requests.post(
                self.api_url,
                headers=headers,
                files=files,
                timeout=self.timeout,
            )

        if response.status_code != 200:
            raise RuntimeError(
                f"OCR API returned status {response.status_code}: "
                f"{response.text[:500]}"
            )

        data = response.json()
        return _normalize_api_response(data)

    @property
    def name(self):
        return "api"


def create_ocr_provider(config=None):
    """Factory function to create the appropriate OCR provider.

    Args:
        config: Config dict. Uses 'ocr_provider' key to determine type.
            Supported values: 'mock' (default), 'api'.

    Returns:
        An instance of BaseOCRProvider.
    """
    if config is None:
        return MockOCRProvider()

    provider_type = config.get("ocr_provider", "mock")

    if provider_type == "mock":
        return MockOCRProvider()
    elif provider_type == "api":
        return APIOCRProvider(
            api_url=config.get("ocr_api_url", ""),
            api_key_env=config.get("ocr_api_key_env", "OCR_API_KEY"),
            timeout=config.get("ocr_timeout", 120),
        )
    else:
        return MockOCRProvider()


def _normalize_api_response(data):
    """Normalize an OCR API response into the standard page list format.

    Handles variations like top-level ``pages`` list or ``results`` list.

    Args:
        data: Parsed JSON response from the OCR API.

    Returns:
        List of page dicts with page_no, ocr_text, ocr_confidence.
    """
    pages_raw = data.get("pages") or data.get("results") or []

    pages = []
    for idx, page in enumerate(pages_raw, start=1):
        pages.append({
            "page_no": page.get("page_no", page.get("page_number", idx)),
            "ocr_text": page.get("ocr_text", page.get("text", "")),
            "ocr_confidence": page.get(
                "ocr_confidence", page.get("confidence", 0.0)
            ),
            **( {"image_url": page["image_url"]}
                if "image_url" in page else {}),
        })

    return pages
