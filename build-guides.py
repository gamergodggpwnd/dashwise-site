#!/usr/bin/env python3
"""Rebuild guide pages from ../guides/*.md (Ben's source). Run: python3 build-guides.py"""
import markdown, re, pathlib, urllib.parse
src = pathlib.Path(__file__).parent.parent / "guides"
out = pathlib.Path(__file__).parent
pages = {"install-home-assistant.md": "install-home-assistant.html",
         "install-your-dashboard.md": "install-your-dashboard.html",
         "recommended-devices.md": "recommended-devices.html"}
links = {"`install-your-dashboard.md`": '<a href="install-your-dashboard.html">Install your dashboard</a>',
         "`install-home-assistant.md`": '<a href="install-home-assistant.html">Set up Home Assistant</a>'}

def dedent_fences(text):
    """Un-indent fenced code blocks so markdown emits <pre><code>, not inline code."""
    lines = text.splitlines()
    out_lines = []
    i, n = 0, len(lines)
    while i < n:
        m = re.match(r'^([ \t]*)```([\w+-]*)[ \t]*$', lines[i])
        if m:
            indent, lang = m.group(1), m.group(2)
            if out_lines and out_lines[-1].strip():
                out_lines.append("")
            out_lines.append(f"```{lang}")
            i += 1
            while i < n:
                line = lines[i]
                if re.match(r'^[ \t]*```[ \t]*$', line):
                    out_lines.append("```")
                    i += 1
                    break
                if indent and line.startswith(indent):
                    line = line[len(indent):]
                out_lines.append(line)
                i += 1
            continue
        out_lines.append(lines[i])
        i += 1
    return "\n".join(out_lines) + ("\n" if text.endswith("\n") else "")

def autolink(m):
    url = m.group(1)
    if "&lt;" in url:
        return url
    return f'<a href="{url}">{url}</a>'

NAV = '''<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{title} | Dashwise</title>
<meta name="description" content="Dashwise guide: remote Home Assistant dashboard setup for homes across Canada and the US. Based in Dieppe, NB."><link rel="stylesheet" href="styles.css"></head>
<body><header><nav class="wrap"><a class="brand" href="index.html">Dashwise</a>
<input type="checkbox" id="nav-toggle" class="nav-check">
<label for="nav-toggle" class="nav-toggle" aria-label="Menu"><span></span></label>
<ul><li><a href="index.html#gallery">Gallery</a></li><li><a href="index.html#styles">Pick a style</a></li><li><a href="index.html#install">Install</a></li><li><a href="index.html#services">Services</a></li><li><a href="index.html#plan">Build your plan</a></li><li><a href="index.html#faq">FAQ</a></li><li><a href="index.html#contact">Contact</a></li></ul></nav></header>
<main class="wrap guide">{body}
<p class="meta" style="margin-top:40px">Stuck? Email <a href="mailto:dashwisesupport@gmail.com">dashwisesupport@gmail.com</a>, or pick a done-for-you tier on the <a href="index.html#services">services</a> list.</p></main>
<footer><div class="wrap">Dashwise · Remote Home Assistant dashboard setups across Canada &amp; the US · based in Dieppe, NB · Not affiliated with Home Assistant or Nabu Casa.</div></footer>
<script>
document.querySelectorAll("nav ul a").forEach(a => a.addEventListener("click", () => {{
  const t = document.getElementById("nav-toggle");
  if (t) t.checked = false;
}}));
</script>
</body></html>'''

for md, html in pages.items():
    text = (src / md).read_text()
    text = "\n".join(l for l in text.splitlines() if not l.startswith(("Draft by Ben","The site needs a disclosure")))
    # Escape placeholders like <that IP> so they are not parsed as HTML tags.
    text = re.sub(r"<(that IP)>", r"&lt;\1&gt;", text)
    text = dedent_fences(text)
    if md == "recommended-devices.md":
        AMZ = "https://www.amazon.ca/s?k={}&tag=dashwise-20"
        AMZ_SPECIFIC = {
            "Home Assistant Green": "https://www.amazon.ca/dp/B0CXVKSG19?tag=dashwise-20",
            "CanaKit Raspberry Pi 5 8GB Starter Kit PRO": "https://www.amazon.ca/dp/B0CRSNCJ6Y?tag=dashwise-20",
            "iPad or Android tablet": "https://www.amazon.ca/Best-Sellers-Computer-Tablets/zgbs/electronics/2690953011?tag=dashwise-20",
        }
        # Label overrides — applied here so guides/ stays untouched.
        text = text.replace(
            "**Raspberry Pi 5 kit (4 GB or 8 GB, case, official power supply)**",
            "**CanaKit Raspberry Pi 5 8GB Starter Kit PRO**",
        )
        text = text.replace("**Wall or kitchen tablet**", "**iPad or Android tablet**")
        def amz_href(label):
            if label in AMZ_SPECIFIC:
                return AMZ_SPECIFIC[label]
            return AMZ.format(urllib.parse.quote_plus(re.sub(r"[(,:].*", "", label).strip()))
        text = re.sub(r"\*\*(.+?)\*\*(.*?)\[AFFILIATE LINK\]", lambda m: f"**{m[1]}**{m[2]}[View on Amazon.ca]({amz_href(m[1])})", text)
        text = re.sub(r"^- ([^*\n]+?)\. \[AFFILIATE LINK\]", lambda m: f"- {m[1]}. [View on Amazon.ca]({AMZ.format(urllib.parse.quote_plus(m[1].split(' or ')[0]))})", text, flags=re.M)
        text = text.replace("# Recommended devices (draft)", "# Recommended devices") + "\n\n*As an Amazon Associate, Dashwise earns from qualifying purchases.*"
    body = markdown.markdown(text, extensions=["tables", "fenced_code"])
    # Amazon affiliate links need disclosure attrs (markdown does not add them).
    body = re.sub(
        r'<a href="(https://www\.amazon\.ca/[^"]+)">',
        r'<a href="\1" rel="sponsored noopener" target="_blank">',
        body,
    )
    # Keep a list going when a fenced block sat inside an item (markdown splits the ol).
    body = re.sub(r"</li>\s*</ol>\s*(<pre>.*?</pre>)\s*<ol>\s*", r"\n\1</li>\n", body, flags=re.S)
    for k, v in links.items():
        body = body.replace(k.replace("`", "<code>", 1).replace("`", "</code>", 1), v)
    body = re.sub(r'(?<![">])(https?://[^\s<)]+)', autolink, body)
    body = body.replace('<a href="http://homeassistant.local:8123">http://homeassistant.local:8123</a>', 'http://homeassistant.local:8123').replace('<a href="http://homeassistant:8123">http://homeassistant:8123</a>', 'http://homeassistant:8123')
    title = re.sub("<.*?>", "", re.search(r"<h1>(.*?)</h1>", body).group(1))
    (out / html).write_text(NAV.format(title=title, body=body))
    print("wrote", html)
