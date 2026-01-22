# Refreshing Google Ads API Token

## Overview

The Google Ads API OAuth token expires periodically (typically after 1-2 days). When this happens, all API calls will fail with authentication errors. This guide shows you how to quickly refresh the token.

## Symptoms of Expired Token

- All Google Ads API calls return errors
- `list_accessible_accounts` tool fails
- `execute_gaql` queries fail with authentication errors

## Quick Refresh Steps

### 1. Run the Token Refresh Script

```bash
uv run python scripts/generate_user_credentials.py -c ~/Desktop/GoogleAdsMCP/client_secret_<your_client_secret>.json
```

### 2. Authorize in Browser

- The script will open your default browser
- Log in to your Google account (if not already logged in)
- Click "Allow" to authorize the application
- The browser will show a success message

### 3. Verify Token Was Saved

The new token is automatically saved to:
```
~/Desktop/GoogleAdsMCP/google-ads.yaml
```

### 4. Restart VS Code

**IMPORTANT:** You must restart VS Code for the MCP server to pick up the new credentials.

1. Close VS Code completely
2. Reopen VS Code
3. The MCP server will automatically load the new token

### 5. Test the Connection

Ask the AI assistant to run a simple query to verify the token is working:
```
"Can you list my accessible Google Ads accounts?"
```

## File Locations Reference

| File | Location | Purpose |
|------|----------|---------|
| **Client Secret** | `~/Desktop/GoogleAdsMCP/client_secret.json` | OAuth client credentials (never expires) |
| **API Token** | `~/Desktop/GoogleAdsMCP/google-ads.yaml` | Refresh token (expires periodically) |
| **Refresh Script** | `scripts/generate_user_credentials.py` | Script to generate new token |

## Troubleshooting

### Script Says "client_secrets_path required"

Make sure you include the `-c` flag with the path to your client secret:
```bash
uv run python scripts/generate_user_credentials.py -c ~/Desktop/GoogleAdsMCP/client_secret.json
```

### Browser Doesn't Open

- Check that you have a default browser set
- Try running the script again
- Manually copy the URL from the terminal and paste it into your browser

### Token Still Not Working After Restart

1. Verify the `google-ads.yaml` file was updated (check the timestamp)
2. Make sure you completely closed and reopened VS Code (not just reloaded window)
3. Check that the file path in your MCP settings points to the correct location

### Can't Find client_secret.json

If you don't have the client secret file:
1. Go to [Google Cloud Console](https://console.cloud.google.com/)
2. Navigate to your project
3. Go to "APIs & Services" → "Credentials"
4. Download the OAuth 2.0 Client ID credentials
5. Save as `client_secret.json` in `~/Desktop/GoogleAdsMCP/`

## Notes

- The client secret (`client_secret.json`) does NOT expire - keep it safe
- The refresh token (`google-ads.yaml`) expires periodically and needs to be regenerated
- Always restart VS Code after refreshing the token
- You can refresh the token as many times as needed - it won't affect your campaigns

