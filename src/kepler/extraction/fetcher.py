"""HTTP fetcher for article content."""

from typing import Optional, Union

import httpx

from kepler.config.constants import USER_AGENT


class ArticleFetcher:
    """Fetches HTML content from URLs."""

    DEFAULT_HEADERS = {
        "User-Agent": USER_AGENT,
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
        "Accept-Language": "en-US,en;q=0.9",
        "Accept-Encoding": "gzip, deflate",
        "Connection": "keep-alive",
    }

    def __init__(
        self,
        timeout: int = 30,
        verify_ssl: bool = True,
        ssl_cert_path: Optional[str] = None,
    ):
        """Initialize the fetcher.

        Args:
            timeout: Request timeout in seconds.
            verify_ssl: Whether to verify SSL certificates.
            ssl_cert_path: Optional path to custom SSL certificate bundle.
        """
        self.timeout = timeout
        self.ssl_cert_path = ssl_cert_path
        # If verify_ssl is False, don't verify. Otherwise use cert path or True.
        self._verify: Union[bool, str] = (
            ssl_cert_path if (verify_ssl and ssl_cert_path) else verify_ssl
        )
        self._client: Optional[httpx.AsyncClient] = None

    async def __aenter__(self) -> "ArticleFetcher":
        """Async context manager entry."""
        self._client = httpx.AsyncClient(
            headers=self.DEFAULT_HEADERS,
            timeout=httpx.Timeout(self.timeout),
            follow_redirects=True,
            verify=self._verify,
        )
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb) -> None:
        """Async context manager exit."""
        if self._client:
            await self._client.aclose()
            self._client = None

    def _get_client(self) -> httpx.AsyncClient:
        """Get or create HTTP client."""
        if self._client is None:
            self._client = httpx.AsyncClient(
                headers=self.DEFAULT_HEADERS,
                timeout=httpx.Timeout(self.timeout),
                follow_redirects=True,
                verify=self._verify,
            )
        return self._client

    async def fetch(self, url: str) -> Optional[str]:
        """Fetch HTML content from URL.

        Args:
            url: URL to fetch.

        Returns:
            HTML content as string, or None on failure.
        """
        try:
            client = self._get_client()
            response = await client.get(url)
            response.raise_for_status()

            # Check content type is HTML
            content_type = response.headers.get("content-type", "")
            if "html" not in content_type.lower():
                return None

            return response.text

        except httpx.HTTPStatusError:
            # HTTP error (4xx, 5xx)
            return None
        except httpx.RequestError:
            # Network error, timeout, etc.
            return None
        except Exception:
            # Any other error
            return None

    async def fetch_with_status(self, url: str) -> tuple[Optional[str], str]:
        """Fetch HTML content and return status.

        Args:
            url: URL to fetch.

        Returns:
            Tuple of (content, status_message).
            Content is None on failure.
        """
        try:
            client = self._get_client()
            response = await client.get(url)
            response.raise_for_status()

            content_type = response.headers.get("content-type", "")
            if "html" not in content_type.lower():
                return None, f"Non-HTML content type: {content_type}"

            return response.text, "success"

        except httpx.HTTPStatusError as e:
            return None, f"HTTP {e.response.status_code}"
        except httpx.TimeoutException:
            return None, "Timeout"
        except httpx.RequestError as e:
            return None, f"Request error: {type(e).__name__}"
        except Exception as e:
            return None, f"Error: {type(e).__name__}"

    async def close(self) -> None:
        """Close the HTTP client."""
        if self._client:
            await self._client.aclose()
            self._client = None
