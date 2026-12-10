"""Cleaning of the Mintlify .mdx pages before chunking.

Only the text OUTSIDE ``` code blocks is cleaned. Code blocks stay exactly as they are,
because answers like the .env variables come from the code.
"""
import re

# Mintlify components used in developers/activities and developers/tutorials.
# Removed by name: a generic <[A-Z]...> regex would also delete placeholders like <YOUR CLIENT ID>.
CALLOUTS = {"Info": "Note", "Note": "Note", "Tip": "Tip", "Warning": "Warning", "Check": "Check"}
WITH_TITLE = ["Card", "Accordion", "Step", "Tab"]
WRAPPERS = ["CardGroup", "Steps", "AccordionGroup", "Tabs", "LinkButton", "Frame"]
SELF_CLOSING = ["ManualAnchor", "YouTubeEmbed"]


def split_frontmatter(text):
    """'---\\ntitle: X\\n---' at the top of the page -> ({'title': 'X'}, rest)"""
    m = re.match(r"---\s*\n(.*?)\n---\s*\n", text, re.S)
    if not m:
        return {}, text
    meta = {}
    for line in m.group(1).splitlines():
        if ":" in line:
            key, value = line.split(":", 1)
            meta[key.strip()] = value.strip().strip("'\"")
    return meta, text[m.end():]


def get_attr(tag, name):
    m = re.search(name + r'\s*=\s*"([^"]*)"', tag)
    return m.group(1) if m else ""


def clean_prose(text, images):
    # 1. import lines for snippets / icons
    text = "\n".join(l for l in text.splitlines() if not re.match(r"\s*import .+ from ['\"].+['\"];?\s*$", l))

    # 2. images: keep the alt text, save the path for the CLIP index (bonus 1)
    def md_image(m):
        images.append((m.group(1), m.group(2)))
        return f"[Image: {m.group(1)}]" if m.group(1) else ""
    text = re.sub(r"!\[([^\]]*)\]\(([^)\s]+)[^)]*\)", md_image, text)

    def html_image(m):
        if m.group(1).startswith("/images/"):
            images.append((get_attr(m.group(0), "alt"), m.group(1)))
        return ""
    text = re.sub(r"<img\b[^>]*?src=\"([^\"]+)\"[^>]*?/?>", html_image, text, flags=re.S)
    text = re.sub(r"<iframe\b.*?(</iframe>|/>)", "", text, flags=re.S)
    text = re.sub(r"<br\s*/?>", "\n", text)

    # 3. Mintlify components
    for name, label in CALLOUTS.items():            # <Warning>x</Warning> -> "Warning: x"
        text = re.sub(rf"<{name}\b[^>]*>\s*", f"{label}: ", text)
        text = re.sub(rf"\s*</{name}>", "", text)
    for name in WITH_TITLE:                          # <Card title="X" href=".."> -> **X**
        text = re.sub(rf"<{name}\b([^>]*)>", lambda m: f"**{get_attr(m.group(1), 'title')}** ", text, flags=re.S)
        text = re.sub(rf"</{name}>", "", text)
    for name in WRAPPERS:
        text = re.sub(rf"</?{name}\b[^>]*>", "", text, flags=re.S)
    for name in SELF_CLOSING:
        text = re.sub(rf"<{name}\b[^>]*/>", "", text, flags=re.S)
    text = re.sub(r"<[A-Z]\w*Icon\b[^>]*/>", "", text)

    # 4. links: keep the text, drop the (relative) url
    text = re.sub(r"\[([^\]]+)\]\(([^)\s]+)\)", r"\1", text)

    # 5. --- lines and {/* comments */}
    text = re.sub(r"^\s*---+\s*$", "", text, flags=re.M)
    text = re.sub(r"\{/\*.*?\*/\}", "", text, flags=re.S)
    return text


def clean_mdx(raw):
    """Returns (title, description, cleaned text, list of (alt, image path))."""
    meta, body = split_frontmatter(raw)
    images, parts, prose, in_code = [], [], [], False
    for line in body.splitlines():
        if line.strip().startswith("```"):
            if not in_code:
                parts.append(clean_prose("\n".join(prose), images))
                prose = []
            in_code = not in_code
            parts.append(line.strip())
        elif in_code:
            parts.append(line)
        else:
            prose.append(line)
    parts.append(clean_prose("\n".join(prose), images))

    text = re.sub(r"\n{3,}", "\n\n", "\n".join(parts)).strip()
    return meta.get("title", ""), meta.get("description", ""), text, images
