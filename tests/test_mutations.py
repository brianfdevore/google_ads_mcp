# Copyright 2025 Google LLC
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#     http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

"""Tests for the mutations module."""

import json
import os
import tempfile
import unittest
from unittest.mock import MagicMock, patch

from ads_mcp.tools import mutations


class TestMutations(unittest.TestCase):
    """Test cases for mutation tools."""

    def setUp(self):
        """Set up test fixtures."""
        # Clear pending plans
        mutations._PENDING_PLANS.clear()
        
        # Create a temporary allowlist file
        self.temp_dir = tempfile.mkdtemp()
        self.allowlist_path = os.path.join(self.temp_dir, "mutation_allowlist.json")
        
        allowlist_data = {
            "allowed_customer_ids": ["7782061295", "1234567890"],
            "updated_at": "2026-01-06T00:00:00"
        }
        
        with open(self.allowlist_path, "w") as f:
            json.dump(allowlist_data, f)
        
        # Patch ROOT_DIR to use temp directory
        self.root_dir_patcher = patch('ads_mcp.tools.mutations.ROOT_DIR', self.temp_dir)
        self.root_dir_patcher.start()
        
        # Reload allowlist
        mutations.load_allowed_customers()

    def tearDown(self):
        """Clean up test fixtures."""
        self.root_dir_patcher.stop()
        if os.path.exists(self.allowlist_path):
            os.remove(self.allowlist_path)
        os.rmdir(self.temp_dir)

    def test_load_allowed_customers(self):
        """Test loading allowed customers from config."""
        allowed = mutations.load_allowed_customers()
        self.assertEqual(allowed, {"7782061295", "1234567890"})

    def test_check_customer_allowed_success(self):
        """Test checking allowed customer succeeds."""
        # Should not raise
        mutations.check_customer_allowed("7782061295")

    def test_check_customer_allowed_failure(self):
        """Test checking disallowed customer fails."""
        from fastmcp.exceptions import ToolError
        
        with self.assertRaises(ToolError) as context:
            mutations.check_customer_allowed("9999999999")
        
        self.assertIn("not in the mutation allowlist", str(context.exception))

    def test_plan_add_keywords(self):
        """Test creating a plan to add keywords."""
        keywords = [
            {"text": "test keyword", "match_type": "PHRASE"},
            {"text": "another keyword", "match_type": "EXACT"}
        ]

        plan = mutations._plan_add_keywords_impl(
            customer_id="7782061295",
            ad_group_id="123456789",
            keywords=keywords
        )

        self.assertEqual(plan["status"], "pending_approval")
        self.assertEqual(plan["operation"], "add_keywords")
        self.assertEqual(plan["customer_id"], "7782061295")
        self.assertEqual(plan["changes"]["count"], 2)
        self.assertIn("plan_id", plan)

        # Verify plan is stored
        self.assertIn(plan["plan_id"], mutations._PENDING_PLANS)

    def test_plan_add_keywords_invalid_match_type(self):
        """Test that invalid match type raises error."""
        from fastmcp.exceptions import ToolError

        keywords = [{"text": "test", "match_type": "INVALID"}]

        with self.assertRaises(ToolError) as context:
            mutations._plan_add_keywords_impl(
                customer_id="7782061295",
                ad_group_id="123456789",
                keywords=keywords
            )

        self.assertIn("Invalid match_type", str(context.exception))

    def test_plan_add_negative_keywords_campaign(self):
        """Test creating a plan to add campaign negative keywords."""
        keywords = [{"text": "free", "match_type": "BROAD"}]

        plan = mutations._plan_add_negative_keywords_impl(
            customer_id="7782061295",
            campaign_id="987654321",
            ad_group_id=None,
            shared_set_id=None,
            keywords=keywords,
            login_customer_id=None
        )

        self.assertEqual(plan["status"], "pending_approval")
        self.assertEqual(plan["operation"], "add_negative_keywords")
        self.assertEqual(plan["target_type"], "campaign")
        self.assertEqual(plan["target_id"], "987654321")

    def test_plan_add_negative_keywords_multiple_targets(self):
        """Test that specifying multiple targets raises error."""
        from fastmcp.exceptions import ToolError

        keywords = [{"text": "test", "match_type": "BROAD"}]

        with self.assertRaises(ToolError) as context:
            mutations._plan_add_negative_keywords_impl(
                customer_id="7782061295",
                campaign_id="123",
                ad_group_id="456",
                shared_set_id=None,
                keywords=keywords,
                login_customer_id=None
            )

        self.assertIn("exactly ONE of", str(context.exception))

    def test_list_pending_plans(self):
        """Test listing pending plans."""
        # Create a plan
        keywords = [{"text": "test", "match_type": "PHRASE"}]
        plan = mutations._plan_add_keywords_impl(
            customer_id="7782061295",
            ad_group_id="123456789",
            keywords=keywords
        )

        # List plans
        result = mutations._list_pending_plans_impl()

        self.assertEqual(result["count"], 1)
        self.assertEqual(len(result["pending_plans"]), 1)
        self.assertEqual(result["pending_plans"][0]["plan_id"], plan["plan_id"])

    def test_cancel_mutation_plan(self):
        """Test canceling a mutation plan."""
        # Create a plan
        keywords = [{"text": "test", "match_type": "PHRASE"}]
        plan = mutations._plan_add_keywords_impl(
            customer_id="7782061295",
            ad_group_id="123456789",
            keywords=keywords
        )

        plan_id = plan["plan_id"]

        # Cancel it
        result = mutations._cancel_mutation_plan_impl(plan_id)

        self.assertEqual(result["status"], "cancelled")
        self.assertEqual(result["plan_id"], plan_id)

        # Verify it's removed
        self.assertNotIn(plan_id, mutations._PENDING_PLANS)


if __name__ == "__main__":
    unittest.main()

