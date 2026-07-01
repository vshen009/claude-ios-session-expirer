# Claude iOS Session Expirer

[中文说明](README.zh-CN.md)

A minimal mitmproxy helper for fixing the Claude iOS/iPadOS app when it is stuck in the stale-login loop:

```text
Something went wrong. Try again.
```

It is intended for your own device only. It does not unban accounts, bypass regional restrictions, or bypass Claude risk controls.

## What It Does

When the Claude iOS app keeps sending stale account/session data, this proxy forces Claude/Anthropic bootstrap API responses to look like an expired login session:

- strips `sessionKey` and `routingHint` from Claude/Anthropic request cookies
- rewrites Claude API responses to `401 Unauthorized`
- returns a `session_expired` JSON body
- sends multiple `Set-Cookie` deletion headers for `sessionKey` and `routingHint`

This is an aggressive reset mode. Use it only for a short repair session, then turn it off immediately.

## Tested Scenario

This was created after Charles Proxy successfully decrypted Claude iOS traffic but the app still stayed on `Something went wrong` after only rewriting:

```text
GET https://claude.ai/api/account? -> 401
```

The working fix was to expand the reset to:

```text
claude.ai/api/*              -> 401 session_expired
a-api.anthropic.com/*        -> 401 session_expired
*.anthropic.com/api|v1 paths -> 401 session_expired
```

## Requirements

- Windows 10/11, macOS, or Linux
- Python 3
- iPhone/iPad and computer on the same Wi-Fi
- temporary trust of the local mitmproxy certificate on the iPhone/iPad

Windows is the easiest path here because the script prints your LAN IP and starts a proxy directly on the host.

## Windows Quick Start

Open PowerShell in this repository and run:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\scripts\start-windows.ps1
```

On first run it creates `.venv` and installs `mitmproxy==11.0.2`. This can take a few minutes.

The script prints something like:

```text
Server: 192.168.123.69
Port:   9091
Certificate URL on iPhone Safari: http://mitm.it
```

If Windows Firewall prompts for access, allow access on your private network.

## iPhone/iPad Steps

1. Keep the proxy script running on the computer.
2. On iPhone/iPad, open:

```text
Settings > Wi-Fi > current Wi-Fi > Configure Proxy > Manual
```

3. Fill in the printed values:

```text
Server: <computer LAN IP>
Port: 9091
```

4. In iPhone/iPad Safari, open:

```text
http://mitm.it
```

5. Install the iOS mitmproxy certificate profile.
6. Trust the certificate:

```text
Settings > General > About > Certificate Trust Settings
```

Enable full trust for the mitmproxy certificate.

7. Force quit the Claude app from the app switcher.
8. Reopen Claude.

## Success Signal

The terminal should show logs like:

```text
[claude-ios-expirer] SESSION_EXPIRED https://claude.ai/api/account? 403 -> 401
[claude-ios-expirer] SESSION_EXPIRED https://a-api.anthropic.com/v1/b 200 -> 401
```

If the repair works, Claude should return to the login screen.

## Cleanup After Success

Do this immediately after Claude returns to the login screen:

1. Stop the proxy terminal with `Ctrl+C`, or run:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\scripts\stop-windows.ps1
```

2. On iPhone/iPad, turn Wi-Fi proxy back to `Off`.
3. Remove the mitmproxy certificate profile:

```text
Settings > General > VPN & Device Management
```

4. Turn off certificate trust if still present:

```text
Settings > General > About > Certificate Trust Settings
```

## Linux/macOS

A simple helper is included:

```bash
bash scripts/start-linux-macos.sh
```

For WSL2: prefer running the Windows script instead. iPhone devices on the LAN usually cannot reach a WSL2 service directly without extra port forwarding/firewall work.

## Changing the Port

Default port is `9091`. To change it:

PowerShell:

```powershell
$env:PORT = "9092"
powershell -NoProfile -ExecutionPolicy Bypass -File .\scripts\start-windows.ps1
```

Bash:

```bash
PORT=9092 bash scripts/start-linux-macos.sh
```

## Troubleshooting

If `http://mitm.it` does not open on iPhone:

- confirm iPhone and computer are on the same Wi-Fi
- confirm the iPhone Wi-Fi proxy Server/Port match the script output
- allow Python/mitmproxy through Windows Firewall
- try another port with `PORT=9092`

If logs show `CONNECT claude.ai` but no `request GET https://claude.ai/...`:

- the mitmproxy certificate is not fully trusted on iPhone
- install the certificate again from `http://mitm.it`
- enable full trust in Certificate Trust Settings

If logs show `SESSION_EXPIRED ... -> 401` but Claude still does not return to login:

- force quit Claude again and reopen
- reboot the iPhone while keeping the proxy enabled, then open Claude once
- if it still fails, the issue may be account, region, device attestation, or another server-side state this local reset cannot fix

## Security Notes

This tool performs local HTTPS interception. While running and trusted by the iPhone, it can decrypt traffic routed through the configured Wi-Fi proxy.

Use it only on your own device, only on a trusted computer, and only for the short repair window. Remove the proxy and certificate immediately after use.

This project does not collect, upload, or persist cookies. It only prints request/rewrite events to the local terminal.

## Disclaimer

Use at your own risk. This is only for clearing stale local login state on your own Claude iOS/iPadOS app. It cannot unban accounts, bypass restrictions, or guarantee recovery.

