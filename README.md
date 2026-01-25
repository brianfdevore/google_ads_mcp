# Google Ads MCP Server

The Google Ads MCP Server is an implementation of the Model Context Protocol (MCP) that enables Large Language Models (LLMs), such as Gemini, to interact directly with the Google Ads API.

This enhanced version includes:
- 🎯 **Multi-Business Support** - Manage multiple businesses with separate context and tracking
- 📊 **Marketing Intelligence** - Business context, product catalogs, and optimization tracking
- 🛍️ **Shopify Integration** - Connect e-commerce data for true ROAS calculations (coming soon)
- 🔄 **Safe Mutations** - Plan-and-apply workflow for making changes
- 💾 **Account Backups** - Create and restore complete account backups

**This is not an officially supported Google product.**

## Disclaimer

Copyright Google LLC. Supported by Google LLC and/or its affiliate(s). This solution, including any related sample code or data, is made available on an “as is,” “as available,” and “with all faults” basis, solely for illustrative purposes, and without warranty or representation of any kind. This solution is experimental, unsupported and provided solely for your convenience. Your use of it is subject to your agreements with Google, as applicable, and may constitute a beta feature as defined under those agreements. To the extent that you make any data available to Google in connection with your use of the solution, you represent and warrant that you have all necessary and appropriate rights, consents and permissions to permit Google to use and process that data. By using any portion of this solution, you acknowledge, assume and accept all risks, known and unknown, associated with its usage and any processing of data by Google, including with respect to your deployment of any portion of this solution in your systems, or usage in connection with your business, if at all. With respect to the entrustment of personal information to Google, you will verify that the established system is sufficient by checking Google's privacy policy and other public information, and you agree that no further information will be provided by Google.

## Getting Started

Follow these instructions to configure and run the Google Ads MCP Server.

### 1. Configure Python Environment

#### For Direct Use

This project needs Python 3.12 with `pipx` or `uv`.

#### For Development

This project uses [`uv`](https://github.com/astral-sh/uv) for dependency management.

Install `uv` and then run the following command to install the required Python packages:

```bash
uv pip sync
```

### 2. Configure Google Ads credentials

This tool requires you to have a `google-ads.yaml` file with your Google Ads API credentials. By default, the application will look for this file in your home directory.

If you don't have one, you can generate it by running the following example from the `google-ads-python` library:
[authentication example](https://github.com/googleads/google-ads-python/blob/main/examples/authentication/generate_user_credentials.py)

Make sure your `google-ads.yaml` file contains the following keys:

- `client_id`
- `client_secret`
- `refresh_token`
- `developer_token`
- `login_customer_id` (optional, but recommended)

### 3. Launch MCP Server

#### For Direct Use with Gemini CLI

Update your Gemini configuration to include the `google-ads-mcp` server. The following is an example of a local MCP server configuration:

```json5
{
  // Other configs...
  "mcpServers": {
    "GoogleAds": {
      "command": "pipx",
      "args": [
        "run",
        "--spec",
        "git+https://github.com/google-marketing-solutions/google_ads_mcp.git",
        "run-mcp-server"
      ],
      "env": {
        "GOOGLE_ADS_CREDENTIALS": "PATH_TO_YAML"
      },
      "timeout": 30000,
      "trust": false
    }
  }
}
```

Once the server is running, you can interact with it using the Gemini CLI. Type `/mcp` in Gemini to see the `Google Ads API` server listed in the results.

#### For Local Development with Gemini CLI

Update your Gemini configuration to include the `google-ads-mcp` server. `[DIRECTORY]` will be the absolute path to the project. The following is an example of a local MCP server configuration:

```json5
{
  // Other configs...
  "mcpServers": {
    "GoogleAds": {
      "command": "uv",
      "args": [
        "run",
        "--directory",
        "[DIRECTORY]",
        "-m",
        "ads_mcp.server"
      ],
      "cwd": "[DIRECTORY]",
      "timeout": 30000,
      "trust": false
    }
  }
}
```

Once the server is running, you can interact with it using the Gemini CLI. Type `/mcp` in Gemini to see the `Google Ads API` server listed in the results.

You can then ask questions like:

- "list all campaigns"
- "show me metrics for campaign `[CAMPAIGN_ID]`"
- "get all ad groups"

#### Direct Launch

To start the server directly, in the project path, run the following command:

```bash
uv run -m ads_mcp.server
```

The server will start and be ready to accept requests.

## Features

### Read-Only Operations
- Execute GAQL queries to retrieve campaign, ad group, keyword, and performance data
- List accessible Google Ads accounts
- Access Google Ads API documentation

### Mutation Operations (Plan-and-Apply Workflow)
The server includes comprehensive mutation capabilities with a safe two-step plan-and-apply workflow:

#### 15 Available Operations

**High Priority (Daily Management):**
- Pause/Enable Keywords, Campaigns, and Ad Groups
- Update Keyword Bids and Campaign Budgets

**Medium Priority (Optimization):**
- Add Keywords and Update Match Types
- Create Responsive Search Ads
- Add Sitelink Extensions
- Update Ad Group Bids
- Add Audiences to Campaigns

**Lower Priority (Setup & Advanced):**
- Create Campaigns and Ad Groups
- Update Bid Adjustments (device targeting)
- Update Campaign Settings
- Add/Remove Negative Keywords

**Safety Features:**
- **Account Allowlist** - Only pre-approved customer IDs can be mutated
- **Plan Preview** - Review all changes before execution
- **Explicit Confirmation** - All mutations require `confirm=True`
- **Two-Step Workflow** - Plan first, then apply

See [docs/MUTATIONS.md](docs/MUTATIONS.md) for detailed documentation on all 15 mutation operations.

### Backup and Restore
Create complete local backups of your Google Ads accounts:

- **Full Account Snapshots** - Export all campaigns, ad groups, keywords, ads, and settings
- **Disaster Recovery** - Restore reference if data is accidentally corrupted
- **Change Tracking** - Compare backups to see what changed over time
- **Audit Trail** - Historical record of account configuration

See [docs/BACKUPS.md](docs/BACKUPS.md) for detailed documentation on backup operations.

### Setup for Mutations

1. Copy the example allowlist file:
   ```bash
   cp mutation_allowlist.json.example mutation_allowlist.json
   ```

2. Edit `mutation_allowlist.json` to include your customer IDs:
   ```json
   {
     "allowed_customer_ids": ["1234567890", "9876543210"]
   }
   ```

3. Use the mutation tools with the plan-and-apply workflow (see [docs/features/mutations.md](docs/features/mutations.md))

## Multi-Business Architecture

This server supports managing multiple businesses, each with its own:
- Google Ads account and campaigns
- Business context and product catalog
- Marketing strategy and goals
- Optimization tracking and history

### Current Businesses

- **skidsteercabs.com** - E-commerce (Customer ID: 1297582970)
- **heavyequipmentdirectory.com** - Directory/Leads (TBD)
- **briandevoreconsulting.com** - Professional Services (TBD)
- **getamplifylocal.com** - SaaS/Services (TBD)

Business context is stored in `ads_mcp/context/businesses/{business_name}/`

See [ads_mcp/context/businesses/README.md](ads_mcp/context/businesses/README.md) for details.

## Documentation

All documentation is organized in the `docs/` directory:

- **[docs/setup/](docs/setup/)** - Getting started guides
  - [quick-start.md](docs/setup/quick-start.md) - 30-minute quick start
  - [augment-setup.md](docs/setup/augment-setup.md) - Augment AI setup
  - [refresh-api-token.md](docs/setup/refresh-api-token.md) - Token refresh

- **[docs/features/](docs/features/)** - Feature documentation
  - [backups.md](docs/features/backups.md) - Backup and restore
  - [mutations.md](docs/features/mutations.md) - Making changes safely

- **[docs/guides/](docs/guides/)** - How-to guides
  - [shopify-integration.md](docs/guides/shopify-integration.md) - Shopify setup

- **[docs/architecture/](docs/architecture/)** - Technical architecture
  - [marketing-intelligence-roadmap.md](docs/architecture/marketing-intelligence-roadmap.md) - Roadmap
  - [repository-enhancements-summary.md](docs/architecture/repository-enhancements-summary.md) - Recent changes

## Contributing

We welcome contributions! Please see our [CONTRIBUTING.md](CONTRIBUTING.md) guide for details.

## License

Google Ads MCP Server is an open-source project licensed under the [APACHE-2.0 License](LICENSE).

## Contact

If you have any questions, suggestions, or feedback, please feel free to open an issue.
