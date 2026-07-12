from pathlib import Path
from urllib.parse import urlparse


def collect_multiline_body() -> str:
    print("\nEnter email body.")
    print("You can use variables: {name}, {email}, {phone}")
    print("Type END on a new line when finished.\n")

    lines = []

    while True:
        line = input()
        if line.strip() == "END":
            break
        lines.append(line)

    body = "\n".join(lines).strip()

    if not body:
        raise ValueError("Email body cannot be empty.")

    return body


def render_template(template: str, contact: dict) -> str:
    return (
        template.replace("{name}", contact.get("name", ""))
        .replace("{email}", contact.get("email", ""))
        .replace("{phone}", contact.get("phone number", ""))
    )


def ask_yes_no(question: str) -> bool:
    while True:
        answer = input(f"{question} (y/n): ").strip().lower()
        if answer in ["y", "yes"]:
            return True
        if answer in ["n", "no"]:
            return False
        print("Please type y or n.")


def collect_file_attachments():
    attachments = []

    if not ask_yes_no("\nAdd file attachments?"):
        return attachments

    print("Enter file paths one by one. Type DONE when finished.")

    while True:
        raw_path = input("File path: ").strip().strip('"')

        if raw_path.upper() == "DONE":
            break

        path = Path(raw_path)

        if not path.exists() or not path.is_file():
            print("Invalid file path. Try again.")
            continue

        attachments.append(path)

    return attachments


def is_valid_url(url: str) -> bool:
    parsed = urlparse(url)
    return parsed.scheme in ["http", "https"] and bool(parsed.netloc)


def collect_link_attachments():
    links = []

    if not ask_yes_no("\nAdd link attachments?"):
        return links

    print("Enter links one by one. Type DONE as label when finished.")

    while True:
        label = input("Link label: ").strip()

        if label.upper() == "DONE":
            break

        url = input("URL: ").strip()

        if not is_valid_url(url):
            print("Invalid URL. Use http:// or https://")
            continue

        links.append({"label": label, "url": url})

    return links


def append_links_to_body(body: str, links: list) -> str:
    if not links:
        return body

    link_lines = ["", "Useful Links:"]

    for link in links:
        link_lines.append(f"- {link['label']}: {link['url']}")

    return body + "\n" + "\n".join(link_lines)