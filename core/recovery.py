from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
import re


class FailureKind(str, Enum):
    TRANSIENT = "transient"
    RATE_LIMITED = "rate_limited"
    AUTH_REQUIRED = "auth_required"
    JS_CHALLENGE = "js_challenge"
    CLIENT_COMPAT = "client_compat"
    CAPTCHA_OR_BOT_CHECK = "captcha_or_bot_check"
    ACCESS_DENIED = "access_denied"
    UNAVAILABLE = "unavailable"
    UNSUPPORTED = "unsupported"
    UNKNOWN = "unknown"


@dataclass(frozen=True)
class Failure:
    kind: FailureKind
    summary: str
    guidance: str


@dataclass(frozen=True)
class RecoveryStep:
    action: str
    delay: int = 0
    client: str = ""


def classify_failure(output: str, return_code: int) -> Failure:
    text = output.lower()

    if any(token in text for token in (
        "captcha", "hcaptcha", "recaptcha", "not a bot", "confirm you're not a bot",
        "automated requests", "robot check",
    )):
        return Failure(
            FailureKind.CAPTCHA_OR_BOT_CHECK,
            "The site is asking for a human or bot verification.",
            "Open the site yourself and follow its instructions; ALIF will not automate or bypass this check.",
        )

    if any(token in text for token in (
        "http error 403", "403 forbidden", "access denied", "forbidden",
        "not authorized to access",
    )):
        return Failure(
            FailureKind.ACCESS_DENIED,
            "The site denied this request.",
            "Check the URL, your access rights, or the site's supported download options. Automatic retries are stopped.",
        )

    if any(token in text for token in (
        "http error 429", "too many requests", "rate limit exceeded", "rate-limit exceeded",
    )):
        return Failure(
            FailureKind.RATE_LIMITED,
            "The site is rate-limiting requests.",
            "Wait before trying again and reduce request frequency. ALIF will not rotate identities or proxies.",
        )

    if any(token in text for token in (
        "sign in to confirm", "login required", "log in to access", "authentication required",
        "age-restricted", "age restricted", "cookies are needed",
    )):
        return Failure(
            FailureKind.AUTH_REQUIRED,
            "This item requires an authenticated session.",
            "If you are authorized to view it, retry using your own browser session after confirming.",
        )

    if re.search(r"\b(?:502|503|504)\b", text) or any(token in text for token in (
        "timed out", "timeout", "temporary failure in name resolution",
        "could not resolve", "connection reset", "connection refused",
        "network is unreachable", "502 bad gateway", "503 service unavailable",
        "504 gateway timeout", "incomplete read", "remote end closed connection",
    )):
        return Failure(
            FailureKind.TRANSIENT,
            "A temporary network or server error occurred.",
            "ALIF will retry a limited number of times with increasing delays.",
        )

    if any(token in text for token in (
        "javascript challenge", "js challenge", "challenge solver", "signature extraction failed",
        "n challenge solving failed", "unable to extract nsig",
    )):
        return Failure(
            FailureKind.JS_CHALLENGE,
            "The extractor reports a JavaScript challenge it could not process.",
            "Update yt-dlp and verify the required QuickJS runtime (`qjs`) is installed and starts correctly.",
        )

    if any(token in text for token in (
        "unsupported player client", "unsupported client", "no compatible player response",
        "player response is missing",
    )):
        return Failure(
            FailureKind.CLIENT_COMPAT,
            "The extractor reports a player-client compatibility issue.",
            "ALIF can try the documented YouTube clients once, then stop.",
        )

    if any(token in text for token in (
        "video unavailable", "private video", "has been removed", "does not exist",
        "not available in your country", "geo restricted", "unavailable",
    )):
        return Failure(
            FailureKind.UNAVAILABLE,
            "The media is unavailable, private, removed, or region-restricted.",
            "Confirm the URL and availability with the site. ALIF will not attempt to bypass access restrictions.",
        )

    if any(token in text for token in (
        "unsupported url", "no suitable extractor", "not a valid url",
        "unsupported webpage url",
    )):
        return Failure(
            FailureKind.UNSUPPORTED,
            "The URL is not supported by the installed yt-dlp version.",
            "Check the URL or update yt-dlp; this source cannot be retried with another client.",
        )

    return Failure(
        FailureKind.UNKNOWN,
        f"Downloader failed with exit code {return_code}.",
        "Check the URL and network, then inspect the final yt-dlp messages before retrying.",
    )


def recovery_steps(
    failure: Failure,
    *,
    is_youtube: bool,
    quickjs_available: bool,
    retry_count: int,
    quickjs_attempted: bool = False,
    client_attempt: int = 0,
) -> tuple[RecoveryStep, ...]:
    if failure.kind == FailureKind.TRANSIENT:
        delays = (2, 6)
        if retry_count < len(delays):
            return (RecoveryStep("retry", delays[retry_count]),)
    if failure.kind == FailureKind.JS_CHALLENGE and is_youtube and quickjs_available and not quickjs_attempted:
        return (RecoveryStep("quickjs"),)
    if failure.kind == FailureKind.CLIENT_COMPAT and is_youtube and client_attempt < 2:
        clients = ("tv,mweb", "android_vr")
        return (RecoveryStep("client", client=clients[client_attempt]),)
    if failure.kind == FailureKind.AUTH_REQUIRED:
        return (RecoveryStep("ask_cookies"),)
    return ()
