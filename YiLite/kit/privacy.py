"""Local release filter for shared results. Never treat arbitrary private data as safe."""
import re

HIDDEN = "[已脱敏]"
# Replace a whole line before segmentation or paging. Never split a matching value
# between two pages, or relay its prefix via a match excerpt or error.
PRIVATE = re.compile(
    r"@[a-z0-9._+-]{1,180}\.[a-z]{2,63}\b"
    r"|(?:[a-z]:[\\/]|\\\\[^\\\r\n ]{1,80}\\|file://|[\\/](?:users|home|private|var|volumes|mnt|root|etc|opt)[\\/]|~[\\/]|%(?:userprofile|appdata|localappdata)%)"
    r"|(?<![A-Za-z0-9/:.])/(?!/)[^\s/]{1,255}(?=/|\s|$)"
    r"|(?:aws[_ -])?(?:secret[_ -])?access[_ -]key(?:[_ -]id)?[ \t]*[=:：]"
    r"|(?:error|exception)[ \t]*[:：]|traceback \(most recent call last\)"
    r"|(?<!\d)(?:\+?86[- ]?)?1[3-9]\d[- ]?\d{4}[- ]?\d{4}(?!\d)"
    r"|(?<!\d)\d{17}[\dx](?!\d)"
    r"|(?<!\d)(?:\d{1,3}\.){3}\d{1,3}(?!\d)|(?:[a-f\d]{2}[:-]){5}[a-f\d]{2}"
    r"|\.local\b|(?:desktop|laptop)-[a-z0-9]{4,18}\b"
    r"|(?:sk[-_]|gh[pousr]_|github_pat_|xox[baprs]-|AKIA)[a-z0-9_-]{8,}"
    r"|(?:bearer|basic)[ \t]+[a-z0-9+/_.=-]{6,}|eyJ[a-z0-9_-]{6,}\.[a-z0-9_-]{6,}\."
    r"|(?:api[ _-]?key|(?:access|refresh|id|auth|service)?[ _-]?token|secret(?:[ _-]?key)?|"
    r"private[ _-]?key|password|passwd|authorization|cookie|hostname|user(?:name)?|device[ _-]?id|"
    r"姓名|联系人|家庭住址|收件人|手机号?|电话|身份证号?|邮箱|密码|口令|密钥|令牌|用户名|主机名|设备名)"
    r"""["' \t]{0,8}[:=：]"""
    r"|(?:https?|ssh|postgres(?:ql)?|mysql)://[^/ \t\r\n]{1,180}@"
    r"|-----BEGIN [A-Z0-9 ]{0,48}PRIVATE KEY-----",
    re.IGNORECASE,
)
BLOCK = re.compile(r"-----BEGIN [A-Z0-9 ]{0,48}PRIVATE KEY-----|traceback \(most recent call last\)", re.I)
LINE = re.compile(r"[^\r\n]+")


def sensitive(text):
    return PRIVATE.search(text) is not None


def view(text):
    """Return an idempotent filtered view; the caller keeps the original hash."""
    if not sensitive(text):
        return text
    if BLOCK.search(text):
        return HIDDEN
    # A field name and its value can be on separate lines, even across a blank line.
    next_value = False

    def mask(match):
        nonlocal next_value
        line = match.group()
        if not line.strip():
            return line
        private = sensitive(line)
        hidden = next_value or private
        next_value = private and line.rstrip().endswith(("=", ":", "："))
        return HIDDEN if hidden else line

    return LINE.sub(mask, text)
