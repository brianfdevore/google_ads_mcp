"""Shopify API client for Google Ads MCP Server.

This module provides a client for interacting with the Shopify Admin API.
"""

import os
from typing import Any, Dict, List, Optional
import httpx
from datetime import datetime, timedelta


class ShopifyClient:
    """Client for Shopify Admin API."""
    
    def __init__(
        self,
        store_url: Optional[str] = None,
        access_token: Optional[str] = None,
        api_version: str = "2024-01"
    ):
        """Initialize Shopify client.
        
        Args:
            store_url: Shopify store URL (e.g., "skidsteercabs.myshopify.com")
                      If not provided, reads from SHOPIFY_STORE_URL env var
            access_token: Admin API access token
                         If not provided, reads from SHOPIFY_ACCESS_TOKEN env var
            api_version: Shopify API version (default: 2024-01)
        """
        self.store_url = store_url or os.getenv("SHOPIFY_STORE_URL")
        self.access_token = access_token or os.getenv("SHOPIFY_ACCESS_TOKEN")
        self.api_version = api_version
        
        if not self.store_url:
            raise ValueError("Shopify store URL not provided. Set SHOPIFY_STORE_URL env var or pass store_url parameter.")
        
        if not self.access_token:
            raise ValueError("Shopify access token not provided. Set SHOPIFY_ACCESS_TOKEN env var or pass access_token parameter.")
        
        # Remove https:// if present
        self.store_url = self.store_url.replace("https://", "").replace("http://", "")
        
        # Base URL for API requests
        self.base_url = f"https://{self.store_url}/admin/api/{self.api_version}"
        
        # HTTP client
        self.client = httpx.Client(
            headers={
                "X-Shopify-Access-Token": self.access_token,
                "Content-Type": "application/json"
            },
            timeout=30.0
        )
    
    def _request(
        self,
        method: str,
        endpoint: str,
        params: Optional[Dict[str, Any]] = None,
        json_data: Optional[Dict[str, Any]] = None,
        return_headers: bool = False
    ) -> Dict[str, Any]:
        """Make a request to the Shopify API.

        Args:
            method: HTTP method (GET, POST, PUT, DELETE)
            endpoint: API endpoint (e.g., "/products.json")
            params: Query parameters
            json_data: JSON body for POST/PUT requests
            return_headers: If True, return (data, headers) tuple

        Returns:
            Response data as dictionary, or (data, headers) tuple if return_headers=True

        Raises:
            httpx.HTTPError: If request fails
        """
        url = f"{self.base_url}{endpoint}"

        response = self.client.request(
            method=method,
            url=url,
            params=params,
            json=json_data
        )

        response.raise_for_status()

        if return_headers:
            return response.json(), dict(response.headers)
        return response.json()
    
    def get(self, endpoint: str, params: Optional[Dict[str, Any]] = None, return_headers: bool = False):
        """Make a GET request."""
        return self._request("GET", endpoint, params=params, return_headers=return_headers)
    
    def post(self, endpoint: str, json_data: Dict[str, Any]) -> Dict[str, Any]:
        """Make a POST request."""
        return self._request("POST", endpoint, json_data=json_data)
    
    def put(self, endpoint: str, json_data: Dict[str, Any]) -> Dict[str, Any]:
        """Make a PUT request."""
        return self._request("PUT", endpoint, json_data=json_data)
    
    def delete(self, endpoint: str) -> Dict[str, Any]:
        """Make a DELETE request."""
        return self._request("DELETE", endpoint)
    
    def get_paginated(
        self,
        endpoint: str,
        params: Optional[Dict[str, Any]] = None,
        limit: int = 250,
        max_results: Optional[int] = None
    ) -> List[Dict[str, Any]]:
        """Get paginated results from Shopify API using Link header pagination.

        Uses Shopify's recommended cursor-based pagination via Link headers and page_info.
        This is more reliable than since_id pagination which can skip products.

        Note: Shopify's REST API does NOT support server-side tag filtering.
        You must fetch all products and filter client-side.

        Args:
            endpoint: API endpoint
            params: Query parameters
            limit: Results per page (max 250)
            max_results: Maximum total results to return (None = all)

        Returns:
            List of all results
        """
        params = params or {}
        params["limit"] = min(limit, 250)

        all_results = []
        page_info = None
        pages_fetched = 0
        max_pages = 1000  # Increased safety limit for large stores (1000 pages * 250 = 250k max)

        while pages_fetched < max_pages:
            # Add page_info for pagination (cursor-based)
            current_params = params.copy()
            if page_info:
                # CRITICAL: When using page_info, we CANNOT include filter parameters
                # Remove all filter parameters that conflict with page_info
                filters_to_remove = ['status', 'created_at_min', 'created_at_max',
                                    'financial_status', 'fulfillment_status']
                for filter_param in filters_to_remove:
                    current_params.pop(filter_param, None)

                current_params["page_info"] = page_info

            # Get response with headers
            data, headers = self.get(endpoint, params=current_params, return_headers=True)

            # Extract results (handle different response formats)
            results = []
            for key in data.keys():
                if isinstance(data[key], list):
                    results = data[key]
                    break

            if not results:
                # No more results
                break

            all_results.extend(results)
            pages_fetched += 1

            # Check if we've hit max_results
            if max_results and len(all_results) >= max_results:
                return all_results[:max_results]

            # Extract next page_info from Link header
            link_header = headers.get('Link', headers.get('link', ''))

            if 'rel="next"' in link_header:
                # Parse Link header to extract page_info
                # Format: '<https://...?page_info=TOKEN>; rel="next"'
                try:
                    next_link = [link.strip() for link in link_header.split(',')
                                if 'rel="next"' in link][0]
                    # Extract page_info parameter
                    page_info = next_link.split('page_info=')[1].split('>')[0].split('&')[0]
                except (IndexError, ValueError):
                    # Couldn't parse Link header, stop pagination
                    break
            else:
                # No next page
                break

        return all_results

    def get_all_orders(self) -> List[Dict[str, Any]]:
        """Get ALL orders from Shopify across all statuses.

        CRITICAL: The /orders.json endpoint defaults to status=open, which only returns
        open orders. To get ALL orders, we must fetch each status separately and combine.

        We cannot use status=any with page_info pagination, so we fetch:
        - status=open (open orders)
        - status=closed (completed orders - this is where most orders are!)
        - status=cancelled (cancelled orders)

        Returns:
            List of all orders combined
        """
        print("Fetching ALL orders (open + closed + cancelled)...")

        all_orders = []
        order_ids_seen = set()

        for status in ['open', 'closed', 'cancelled']:
            print(f"  Fetching {status} orders...")
            orders = self.get_paginated("/orders.json", params={"status": status})
            print(f"    Retrieved {len(orders)} {status} orders")

            # Deduplicate by order ID
            for order in orders:
                order_id = order.get('id')
                if order_id and order_id not in order_ids_seen:
                    all_orders.append(order)
                    order_ids_seen.add(order_id)

        print(f"Total unique orders: {len(all_orders)}")
        return all_orders
    
    def close(self):
        """Close the HTTP client."""
        self.client.close()
    
    def __enter__(self):
        """Context manager entry."""
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit."""
        self.close()

