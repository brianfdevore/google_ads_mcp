# Using Google Ads MCP Server with Augment Code

This guide explains how to set up and use the Google Ads MCP Server with Augment Code for querying Google Ads data directly from your AI assistant.

## Prerequisites

Before you begin, ensure you have:

1. **Python 3.12+** installed
2. **uv** package manager installed (`brew install uv` on macOS)
3. **Google Ads API credentials** configured in a `google-ads.yaml` file
4. **Augment Code** installed and running

## Google Ads Credentials Setup

Your `google-ads.yaml` file should be located at a known path (e.g., `~/Desktop/GoogleAdsMCP/google-ads.yaml`) and contain:

```yaml
developer_token: YOUR_DEVELOPER_TOKEN
client_id: YOUR_CLIENT_ID
client_secret: YOUR_CLIENT_SECRET
refresh_token: YOUR_REFRESH_TOKEN
login_customer_id: "YOUR_MANAGER_ACCOUNT_ID"
use_proto_plus: True
```

**Important Notes:**
- `login_customer_id` should be digits only (no dashes)
- `use_proto_plus` must be set to `True`
- See the main [README.md](../README.md) for instructions on generating these credentials

## Installation

1. Clone or navigate to the repository:
   ```bash
   cd /Users/brian/Source/bdc/tools/mcp-servers/google_ads_mcp
   ```

2. Install dependencies:
   ```bash
   uv sync
   ```

## Testing the MCP Server Locally

Before configuring Augment, verify the server works:

### Option 1: Test with STDIO Transport (for MCP clients)

```bash
GOOGLE_ADS_CREDENTIALS=~/Desktop/GoogleAdsMCP/google-ads.yaml uv run -m ads_mcp.stdio
```

You should see:
```
mcp server starting...
╭─────────────────────────────────────────────────────────────────────────────╮
│                        FastMCP 2.14.1                                       │
│                    🖥  Server name: Google Ads API                           │
│                    📦 Transport:   STDIO                                    │
╰─────────────────────────────────────────────────────────────────────────────╯
```

Press `Ctrl+C` to stop the server.

### Option 2: Test with HTTP Transport (for web-based clients)

```bash
GOOGLE_ADS_CREDENTIALS=~/Desktop/GoogleAdsMCP/google-ads.yaml uv run -m ads_mcp.server
```

The server will start on `http://127.0.0.1:8000/mcp`

### Option 3: Test Credentials Only

Run the test script to verify your Google Ads API credentials:

```bash
GOOGLE_ADS_CREDENTIALS=~/Desktop/GoogleAdsMCP/google-ads.yaml uv run python scripts/test_credentials.py
```

Expected output:
```
✅ Successfully loaded Google Ads client!
✅ Successfully connected to Google Ads API!
Found 4 accessible customer(s):
  - Customer ID: 1297582970
  - Customer ID: 9093190815
  ...
```

## Configuring Augment Code

### Method 1: Import from JSON (Recommended)

1. Use the provided configuration file: `augment-mcp-config.json`

2. In Augment Code:
   - Go to **Settings > Tools**
   - Click **"Import from JSON"**
   - Select: `/Users/brian/Source/bdc/tools/mcp-servers/google_ads_mcp/augment-mcp-config.json`

### Method 2: Manual Configuration

1. In Augment Code, go to **Settings > Tools**

2. Click **"Add MCP"**

3. Fill in the configuration:
   - **Name**: `google-ads`
   - **Command**: `uv`
   - **Args** (one per line):
     ```
     run
     --directory
     /Users/brian/Source/bdc/tools/mcp-servers/google_ads_mcp
     -m
     ads_mcp.stdio
     ```
   - **Environment Variables**:
     - **Key**: `GOOGLE_ADS_CREDENTIALS`
     - **Value**: `/Users/brian/Desktop/GoogleAdsMCP/google-ads.yaml`

4. Click **Save**

## Using the MCP Server in Augment Code

Once configured, the MCP server will automatically start when you begin a new Augment session. You can interact with it using natural language:

### Example Queries

**List accessible accounts:**
```
Show me all my Google Ads accounts
```

**Get account information:**
```
Get information about Google Ads account 778-206-1295
```

**Query campaigns:**
```
List all campaigns in account 7782061295
```

**Get performance metrics:**
```
Show me the last 30 days of performance data for account 7782061295
```

### Available MCP Tools

The server provides two main tools:

1. **`list_accessible_accounts()`**
   - Lists all Google Ads customer IDs accessible with your credentials
   - No parameters required

2. **`execute_gaql(query, customer_id, login_customer_id?)`**
   - Executes Google Ads Query Language (GAQL) queries
   - Parameters:
     - `query`: The GAQL query string
     - `customer_id`: The customer ID to query (digits only, no dashes)
     - `login_customer_id`: (Optional) Manager account ID for authentication

## Troubleshooting

### Server won't start

**Error**: `FileNotFoundError: Google Ads credentials YAML file is not found`

**Solution**: Verify the path in your environment variable or configuration:
```bash
ls -la ~/Desktop/GoogleAdsMCP/google-ads.yaml
```

### Missing `use_proto_plus` key

**Error**: `ValueError: The client library configuration is missing the required "use_proto_plus" key`

**Solution**: Add `use_proto_plus: True` to your `google-ads.yaml` file

### Invalid customer ID format

**Error**: Customer ID errors in queries

**Solution**: Remove dashes from customer IDs. Use `7782061295` instead of `778-206-1295`

### Permission errors

**Error**: Access denied or authentication errors

**Solution**: 
- Verify your `developer_token` is approved
- Check that your `refresh_token` is still valid
- Ensure the customer ID you're querying is accessible with your credentials

## Additional Resources

- [Google Ads API Documentation](https://developers.google.com/google-ads/api/docs/start)
- [GAQL Query Language Guide](https://developers.google.com/google-ads/api/docs/query/overview)
- [Main Project README](../README.md)
- [MCP Protocol Documentation](https://modelcontextprotocol.io/)

## Quick Reference

### Start Server (STDIO)
```bash
GOOGLE_ADS_CREDENTIALS=~/Desktop/GoogleAdsMCP/google-ads.yaml uv run -m ads_mcp.stdio
```

### Start Server (HTTP)
```bash
GOOGLE_ADS_CREDENTIALS=~/Desktop/GoogleAdsMCP/google-ads.yaml uv run -m ads_mcp.server
```

### Test Credentials
```bash
GOOGLE_ADS_CREDENTIALS=~/Desktop/GoogleAdsMCP/google-ads.yaml uv run python scripts/test_credentials.py
```

### Configuration File Location
```
/Users/brian/Source/bdc/tools/mcp-servers/google_ads_mcp/augment-mcp-config.json
```

