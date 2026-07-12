def render_template(template: str, contact: dict) -> str:
    return (
        template.replace("{name}", contact.get("name", ""))
        .replace("{email}", contact.get("email", ""))
        .replace("{phone}", contact.get("phone number", ""))
    )


def append_links_to_body(body: str, links: list) -> str:
    if not links:
        return body

    lines = ["", "Useful Links:"]

    for link in links:
        lines.append(f"- {link['label']}: {link['url']}")

    return body + "\n" + "\n".join(lines)


def build_first_email_preview(body_template: str, contact: dict, links: list):
    body = render_template(body_template, contact)
    return append_links_to_body(body, links)