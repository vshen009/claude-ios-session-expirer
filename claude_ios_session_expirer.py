from mitmproxy import http

SESSION_EXPIRED_BODY = (
    '{"type":"error","error":{"type":"authentication_error",'
    '"message":"session_expired","details":{"error_code":"session_expired"}}}'
)

COOKIE_DELETIONS = [
    "sessionKey=; Max-Age=0; Expires=Thu, 01 Jan 1970 00:00:00 GMT; Path=/; Secure; HttpOnly; SameSite=None",
    "sessionKey=; Max-Age=0; Expires=Thu, 01 Jan 1970 00:00:00 GMT; Path=/; Domain=claude.ai; Secure; HttpOnly; SameSite=None",
    "sessionKey=; Max-Age=0; Expires=Thu, 01 Jan 1970 00:00:00 GMT; Path=/; Domain=.claude.ai; Secure; HttpOnly; SameSite=None",
    "sessionKey=; Max-Age=0; Expires=Thu, 01 Jan 1970 00:00:00 GMT; Path=/; Domain=anthropic.com; Secure; HttpOnly; SameSite=None",
    "sessionKey=; Max-Age=0; Expires=Thu, 01 Jan 1970 00:00:00 GMT; Path=/; Domain=.anthropic.com; Secure; HttpOnly; SameSite=None",
    "routingHint=; Max-Age=0; Expires=Thu, 01 Jan 1970 00:00:00 GMT; Path=/; Secure; SameSite=None",
    "routingHint=; Max-Age=0; Expires=Thu, 01 Jan 1970 00:00:00 GMT; Path=/; Domain=claude.ai; Secure; SameSite=None",
    "routingHint=; Max-Age=0; Expires=Thu, 01 Jan 1970 00:00:00 GMT; Path=/; Domain=.claude.ai; Secure; SameSite=None",
    "routingHint=; Max-Age=0; Expires=Thu, 01 Jan 1970 00:00:00 GMT; Path=/; Domain=anthropic.com; Secure; SameSite=None",
    "routingHint=; Max-Age=0; Expires=Thu, 01 Jan 1970 00:00:00 GMT; Path=/; Domain=.anthropic.com; Secure; SameSite=None",
]

CLAUDE_HOSTS = {"claude.ai", "claude.com", "a-api.anthropic.com"}
COOKIE_NAMES = ("sessionKey", "routingHint")


def _host_matches(host: str) -> bool:
    host = (host or "").lower().rstrip(".")
    return host in CLAUDE_HOSTS or host.endswith(".anthropic.com")


def _strip_cookie_header(value: str) -> str:
    kept = []
    for part in value.split(";"):
        item = part.strip()
        if not item:
            continue
        if any(item.startswith(name + "=") for name in COOKIE_NAMES):
            continue
        kept.append(item)
    return "; ".join(kept)


def _should_rewrite(flow: http.HTTPFlow) -> bool:
    host = (flow.request.host or "").lower().rstrip(".")
    path = (flow.request.path or "").split("?", 1)[0]

    if host == "claude.ai" and path.startswith("/api/"):
        return True
    if host == "a-api.anthropic.com":
        return True
    if host.endswith(".anthropic.com") and path.startswith(("/api/", "/v1/")):
        return True
    return False


def _expire_cookies(flow: http.HTTPFlow) -> None:
    flow.response.headers["content-type"] = "application/json"
    flow.response.headers["x-claude-ios-reset"] = "aggressive"
    for cookie in COOKIE_DELETIONS:
        flow.response.headers.add("set-cookie", cookie)


def http_connect(flow: http.HTTPFlow) -> None:
    host = (flow.request.host or "").lower().rstrip(".")
    port = getattr(flow.request, "port", "")
    print(f"[claude-ios-expirer] CONNECT {host}:{port}")


def request(flow: http.HTTPFlow) -> None:
    if not _host_matches(flow.request.host):
        return

    cookie_header = flow.request.headers.get("cookie")
    if cookie_header:
        stripped = _strip_cookie_header(cookie_header)
        if stripped:
            flow.request.headers["cookie"] = stripped
        else:
            del flow.request.headers["cookie"]
        print(f"[claude-ios-expirer] stripped stale cookies for https://{flow.request.host}{flow.request.path}")

    print(f"[claude-ios-expirer] request {flow.request.method} https://{flow.request.host}{flow.request.path}")


def response(flow: http.HTTPFlow) -> None:
    if not _host_matches(flow.request.host):
        return

    if _should_rewrite(flow):
        old_status = flow.response.status_code
        flow.response.status_code = 401
        flow.response.reason = "Unauthorized"
        flow.response.text = SESSION_EXPIRED_BODY
        _expire_cookies(flow)
        print(f"[claude-ios-expirer] SESSION_EXPIRED https://{flow.request.host}{flow.request.path} {old_status} -> 401")
    else:
        _expire_cookies(flow)
        print(f"[claude-ios-expirer] pass+expire {flow.response.status_code} https://{flow.request.host}{flow.request.path}")
