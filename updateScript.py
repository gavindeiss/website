"""Update generated sections of the website."""

from html import escape
from pathlib import Path
import re
from urllib.parse import quote
from zipfile import ZipFile
from xml.etree import ElementTree


ROOT = Path(__file__).parent
WRITING_PAGE = ROOT / "writing" / "index.html"
BLOG_PAGE = ROOT / "blog" / "welcome.html"
HOME_PAGE = ROOT / "index.html"
POETRY_ROOT = ROOT / "writing" / "poems"
STORY_ROOT = ROOT / "writing" / "shortStories"
SATIRE_ROOT = ROOT / "writing" / "satire"
BLOG_ENTRY_ROOT = ROOT / "blog" / "entries"
STORY_PAGE_ROOT = STORY_ROOT / "pages"
SATIRE_PAGE_ROOT = SATIRE_ROOT / "pages"
BLOG_PAGE_ROOT = ROOT / "blog" / "pages"
DOCX_NAMESPACE = {"w": "http://schemas.openxmlformats.org/wordprocessingml/2006/main"}

POETRY_CATEGORIES = (
	("haikusAndTanka", "haiku-tanka", "Haiku &amp; Tanka"),
	("freeForm", "free-form", "Free-form"),
)


def sort_key(path):
	"""Sort numbered poem files and year folders numerically when possible."""
	value = path.stem if path.is_file() else path.name
	return (0, int(value)) if value.isdigit() else (1, value.lower())


def format_poem(text):
	"""Escape poem text without changing its whitespace or line breaks."""
	return escape(text)


def poem_preview(text, max_lines=5):
	lines = text.splitlines()
	if len(lines) <= max_lines:
		return text, False
	preview_lines = lines[:max_lines]
	return "\n".join(preview_lines), True


def build_poetry_view(folder_name, view_id, heading):
	category_root = POETRY_ROOT / folder_name
	years = sorted((path for path in category_root.iterdir() if path.is_dir()), key=sort_key)
	output = [
		f'        <div class="poetry-view{" is-visible" if view_id == "haiku-tanka" else ""}" id="{view_id}"{" hidden" if view_id != "haiku-tanka" else ""}>',
		f"            <h3>{heading}</h3>",
	]

	for year in years:
		poems = sorted(year.glob("*.txt"), key=sort_key)
		if not poems:
			continue

		year_id = f"{view_id}-{year.name}"
		output.extend([
			f'            <section class="poetry-year" aria-labelledby="{year_id}">',
			f'                <h4 id="{year_id}">{escape(year.name)}</h4>',
		])

		for poem in poems:
			poem_text = poem.read_text(encoding="utf-8")
			preview, expandable = poem_preview(poem_text)
			if expandable:
				output.extend([
					'                <article class="writing-entry poem-entry poem-entry--expandable" role="button" tabindex="0" aria-expanded="false">',
					'                    <p class="entry-label">Untitled</p>',
					f'                    <pre class="poem-text poem-text-preview">{format_poem(preview)}</pre>',
					f'                    <pre class="poem-text poem-text-full">{format_poem(poem_text)}</pre>',
					'                    <button class="poem-toggle" type="button" aria-expanded="false">View full entry</button>',
					'                </article>',
				])
			else:
				output.extend([
					'                <article class="writing-entry poem-entry poem-entry--static" aria-expanded="false">',
					'                    <p class="entry-label">Untitled</p>',
					f'                    <pre class="poem-text poem-text-full">{format_poem(poem_text)}</pre>',
					'                </article>',
				])

		output.extend([
			"            </section>",
		])

	output.append("        </div>")
	return "\n".join(output)


def build_poetry_markup():
	return "\n\n".join(
		build_poetry_view(folder_name, view_id, heading)
		for folder_name, view_id, heading in POETRY_CATEGORIES
	)


def story_parts(path):
	if path.suffix.lower() == ".docx":
		return docx_parts(path)

	lines = path.read_text(encoding="utf-8").splitlines()
	if not lines:
		raise ValueError(f"Story file is empty: {path}")

	title = lines[0].strip()
	body = "\n".join(lines[1:]).lstrip("\n")
	body_html = escape(body)
	body_html = body_html.replace("[[gray]]", '<span class="story-text-muted">')
	body_html = body_html.replace("[[/gray]]", "</span>")
	return title, body, f'<pre class="story-text">{body_html}</pre>'


def docx_parts(path):
	w_namespace = DOCX_NAMESPACE["w"]
	left_attribute = "{" + w_namespace + "}left"
	first_line_attribute = "{" + w_namespace + "}firstLine"

	with ZipFile(path) as archive:
		document = ElementTree.fromstring(archive.read("word/document.xml"))

	paragraphs = document.findall(".//w:body/w:p", DOCX_NAMESPACE)
	if not paragraphs:
		raise ValueError(f"DOCX file has no paragraphs: {path}")

	paragraph_data = []
	for paragraph in paragraphs:
		paragraph_text = []
		paragraph_html = []
		for run in paragraph.findall("w:r", DOCX_NAMESPACE):
			properties = run.find("w:rPr", DOCX_NAMESPACE)
			plain_content = []
			content = []
			for child in run:
				if child.tag == f'{{{DOCX_NAMESPACE["w"]}}}t':
					text = child.text or ""
					plain_content.append(text)
					content.append(escape(text))
				elif child.tag == f'{{{DOCX_NAMESPACE["w"]}}}tab':
					plain_content.append("\t")
					content.append("\t")
				elif child.tag == f'{{{DOCX_NAMESPACE["w"]}}}br':
					plain_content.append("\n")
					content.append("\n")

			run_html = "".join(content)
			if properties is not None:
				if properties.find("w:b", DOCX_NAMESPACE) is not None:
					run_html = f"<strong>{run_html}</strong>"
				if properties.find("w:i", DOCX_NAMESPACE) is not None:
					run_html = f"<em>{run_html}</em>"
				if properties.find("w:u", DOCX_NAMESPACE) is not None:
					run_html = f"<u>{run_html}</u>"

			paragraph_text.append("".join(plain_content))
			paragraph_html.append(run_html)

		text = "".join(paragraph_text)
		if not text.strip():
			continue
		paragraph_properties = paragraph.find("w:pPr", DOCX_NAMESPACE)
		style = []
		if paragraph_properties is not None:
			indent = paragraph_properties.find("w:ind", DOCX_NAMESPACE)
			if indent is not None:
				left = indent.get(left_attribute)
				first_line = indent.get(first_line_attribute)
				if left:
					style.append(f"margin-left: {int(left) / 15:g}px")
				if first_line:
					style.append(f"text-indent: {int(first_line) / 15:g}px")
		paragraph_data.append((text, "".join(paragraph_html), "; ".join(style)))

	title = re.sub(r"(?<=[a-z])(?=[A-Z])", " ", path.stem)
	title = re.sub(r"[_-]+", " ", title).strip().title()
	body_parts = paragraph_data
	body = "\n".join(text for text, _, _ in body_parts)
	body_html_parts = []
	for _, html, style in body_parts:
		style_attribute = f' style="{style}"' if style else ""
		body_html_parts.append(f'<p{style_attribute}>{html or "<br>"}</p>')
	body_html = "\n".join(body_html_parts)
	return title, body, f'<div class="story-text">{body_html}</div>'


def story_slug(path):
	return re.sub(r"[^a-z0-9]+", "-", path.stem.lower()).strip("-")


def story_excerpt(text, limit=280):
	clean_text = re.sub(r"\[\[/?gray\]\]", "", text)
	clean_text = re.sub(r"\s+", " ", clean_text).strip()
	if len(clean_text) <= limit:
		return clean_text
	return clean_text[:limit].rsplit(" ", 1)[0] + "..."


def blog_entry_parts(path):
	lines = path.read_text(encoding="utf-8").splitlines()
	if not lines:
		raise ValueError(f"Blog entry file is empty: {path}")

	title = "Untitled"
	posted = ""
	body_lines = []
	in_body = False

	for line in lines:
		trimmed = line.strip()
		if not in_body:
			if not trimmed:
				continue
			if trimmed.startswith("Title:"):
				title = trimmed.replace("Title:", "", 1).strip()
				continue
			if trimmed.startswith("Posted:"):
				posted = trimmed.replace("Posted:", "", 1).strip()
				continue
			in_body = True

		body_lines.append(line.rstrip())

	body = "\n".join(body_lines).strip()

	return title, posted, body


def blog_inline_html(text):
	formatted = escape(text)
	formatted = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", formatted)
	return re.sub(
		r"\[([^\[\]]+)\]\((https?://[^)\s]+)\)",
		r'<a href="\2">\1</a>',
		formatted,
	)


def blog_entry_body_html(text):
	paragraphs = []
	for paragraph in re.split(r"\n\s*\n", text.strip()):
		lines = paragraph.splitlines()
		list_items = [re.fullmatch(r"\s*[-*]\s+(.+)", line) for line in lines]
		if lines and all(list_items):
			items = "\n".join(
				f"<li>{blog_inline_html(item.group(1))}</li>"
				for item in list_items
			)
			paragraphs.append(f"<ul>{items}</ul>")
			continue

		formatted = "<br>".join(blog_inline_html(line) for line in lines)
		paragraphs.append(f"<p>{formatted}</p>")
	return "\n".join(paragraphs) if paragraphs else "<p></p>"


def blog_entry_audio_html(entry):
	if entry.parent == BLOG_ENTRY_ROOT:
		return ""

	audio_types = {
		".mp3": "audio/mpeg",
		".m4a": "audio/mp4",
		".mp4": "audio/mp4",
		".ogg": "audio/ogg",
		".wav": "audio/wav",
		".webm": "audio/webm",
	}
	audio_files = sorted(
		(
			path for path in entry.parent.rglob("*")
			if path.is_file() and path.suffix.lower() in audio_types
		),
		key=lambda path: path.relative_to(entry.parent).as_posix().lower(),
	)
	if not audio_files:
		return ""

	featured_order = (
		"sugar_spice_and_everything_nice_Q4_2026.wav",
		"peach_and_toad_2026_Q4.wav",
		"cleopatra_isis_2026_Q4.wav",
	)
	audio_by_name = {path.name: path for path in audio_files}
	featured_files = [audio_by_name[name] for name in featured_order if name in audio_by_name]

	def build_player(audio_file):
		relative_path = audio_file.relative_to(entry.parent).as_posix()
		source = f"../entries/{quote(entry.parent.name)}/{quote(relative_path)}"
		caption = re.sub(r"_(?:Q4_2026|2026_Q4)$", "", audio_file.stem, flags=re.IGNORECASE)
		caption = escape(caption.replace("_", " ").title())
		return (
			f'<figure class="entry-media"><figcaption>{caption}</figcaption>'
			f'<audio controls preload="metadata"><source src="{source}" type="{audio_types[audio_file.suffix.lower()]}">'
			"Your browser does not support embedded audio.</audio></figure>"
		)

	full_tracks = "".join(build_player(path) for path in audio_files)
	featured_tracks = "".join(build_player(path) for path in featured_files)
	audio_menu = (
		'<details class="entry-audio">'
		f"<summary>All {len(audio_files)} full tracks</summary>"
		f'<div class="entry-audio-list">{full_tracks}</div>'
		"</details>"
	)
	if not featured_files:
		return audio_menu

	featured_menu = (
		'<section class="entry-audio-featured" aria-label="Featured tracks">'
		f"<h2>Preview the first {len(featured_files)} tracks</h2>{featured_tracks}"
		"</section>"
	)
	return f"{audio_menu}\n{featured_menu}"


def blog_entry_image_html(entry):
	if entry.parent == BLOG_ENTRY_ROOT:
		return ""

	image_types = {".avif", ".gif", ".jpeg", ".jpg", ".png", ".webp"}
	image_files = sorted(
		(
			path for path in entry.parent.rglob("*")
			if path.is_file() and path.suffix.lower() in image_types
		),
		key=lambda path: path.relative_to(entry.parent).as_posix().lower(),
	)
	if not image_files:
		return ""

	figures = []
	for image_file in image_files:
		relative_path = image_file.relative_to(entry.parent).as_posix()
		source = f"../entries/{quote(entry.parent.name)}/{quote(relative_path)}"
		if image_file.stem.lower().startswith("divine_fem_albumart"):
			caption = "Divine Feminine album art (work in progress)"
			alt = "Photograph of work-in-progress Divine Feminine album art"
		elif image_file.stem.lower().startswith("kent_tavern"):
			caption = "Kent Tavern (work in progress)"
			alt = "Photograph of a work-in-progress drawing of a tavern"
		else:
			caption = re.sub(
				r"_(?:WIP_)?(?:Q4_2026|2026_Q4)$",
				"",
				image_file.stem,
				flags=re.IGNORECASE,
			)
			caption = caption.replace("_", " ").title()
			alt = caption
		figures.append(
			f'<figure class="entry-image"><img src="{source}" alt="{escape(alt)}" loading="lazy" decoding="async">'
			f"<figcaption>{escape(caption)}</figcaption></figure>"
		)
	return (
		'<details class="entry-art">'
		"<summary>Basquiet, but worse. Click at your own risk</summary>"
		f'<div class="entry-image-gallery">{"".join(figures)}</div>'
		"</details>"
	)


def build_blog_post_page(title, posted, body_html, audio_html="", image_html=""):
	content_html = "\n".join(
		part for part in (body_html, audio_html, image_html) if part
	)
	return f'''<!DOCTYPE html>
<html lang="en">

<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">

    <title>{escape(title)} | Blog</title>

    <link rel="stylesheet" href="../../writing/writing.css">
</head>

<body>

<header>
    <div class="page-heading">
        <h1>{escape(title)}</h1>
        <a class="support-link" href="../../support/">Support</a>
    </div>

    <hr>

    <nav>
        <a href="../../">Home</a>
        |
        <a href="../welcome.html">Back to Blog</a>
    </nav>

    <hr>
</header>

<main>
    <article class="blog-entry">
        <header class="blog-entry-header">
            <p class="blog-entry-meta">Posted <time>{escape(posted)}</time></p>
        </header>
        <div class="blog-entry-content">
{content_html}
        </div>
    </article>
</main>

</body>
</html>
'''


def build_blog_preview(title, posted, body, slug, href):
	excerpt = re.sub(r"\s+", " ", body).strip()
	if len(excerpt) > 180:
		excerpt = excerpt[:180].rsplit(" ", 1)[0] + "..."
	return f'''        <article class="blog-entry">
            <header class="blog-entry-header">
                <h3>{escape(title)}</h3>
                <p class="blog-entry-meta">Posted <time>{escape(posted)}</time></p>
            </header>
            <div class="blog-entry-content">
                <p>{escape(excerpt)}</p>
                <p><a href="{href}">View full entry →</a></p>
            </div>
        </article>'''


def blog_entry_slug(entry):
	if entry.parent == BLOG_ENTRY_ROOT:
		return entry.stem
	return entry.parent.name.removesuffix(".txt")


def build_blog_markup(link_target):
	entries = sorted(
		(path for path in BLOG_ENTRY_ROOT.rglob("*.txt") if path.is_file()),
		key=blog_entry_slug,
		reverse=True,
	)
	if not entries:
		return '''        <article class="writing-entry">
            <p class="entry-label">Blog</p>
            <h3>Coming soon</h3>
            <p>There are no blog posts yet.</p>
        </article>'''

	BLOG_PAGE_ROOT.mkdir(exist_ok=True)
	output = []
	for entry in entries:
		title, posted, body = blog_entry_parts(entry)
		if not body:
			print(f"Skipping blog entry without narrative content: {entry}")
			continue
		slug = blog_entry_slug(entry)
		(BLOG_PAGE_ROOT / f"{slug}.html").write_text(
			build_blog_post_page(
				title,
				posted,
				blog_entry_body_html(body),
				blog_entry_audio_html(entry),
				blog_entry_image_html(entry),
			),
			encoding="utf-8",
		)
		output.append(build_blog_preview(title, posted, body, slug, f"{link_target}/{slug}.html"))

	return "\n\n".join(output)


def build_story_page(title, body_html, label="Short Story"):
	return f'''<!DOCTYPE html>
<html lang="en">

<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">

    <title>{escape(title)} | Writing</title>

	<link rel="stylesheet" href="../../writing.css">
</head>

<body>

<header>
    <div class="page-heading">
        <h1>{escape(title)}</h1>
		<a class="support-link" href="../../../support/">Support</a>
    </div>

    <hr>

    <nav>
		<a href="../../../">Home</a>
        |
		<a href="../../">Back to Writing</a>
    </nav>

    <hr>
</header>

<main>
    <article class="story-page">
        <p class="entry-label">{escape(label)}</p>
		{body_html}
    </article>
</main>

</body>
</html>
'''


def build_satire_page(title, body_html):
	return build_story_page(title, body_html, "Satire")


def build_story_markup():
	stories = sorted(STORY_ROOT.glob("**/*"), key=lambda path: (sort_key(path.parent), sort_key(path)))
	stories = [
		story for story in stories
		if story.is_file() and not story.name.startswith("~$")
		and story.suffix.lower() in {".txt", ".docx"} and story.stat().st_size
	]
	if not stories:
		return '''        <article class="writing-entry">
            <p class="entry-label">Coming soon</p>
            <h3>A place for short stories</h3>
            <p>
                This is where short stories can live. Replace this
                placeholder with a story, title, and any details you want to
                share.
            </p>
        </article>'''

	STORY_PAGE_ROOT.mkdir(exist_ok=True)
	output = []
	for story in stories:
		title, body, body_html = story_parts(story)
		slug = story_slug(story)
		if story.parent != STORY_ROOT:
			slug = f"{story.parent.name}-{slug}"
		(STORY_PAGE_ROOT / f"{slug}.html").write_text(
			build_story_page(title, body_html), encoding="utf-8"
		)
		output.extend([
			'        <article class="writing-entry story-preview">',
			f'            <p class="entry-label">Short Story</p>',
			f'            <h3>{escape(title)}</h3>',
			f'            <p>{escape(story_excerpt(body))}</p>',
			f'            <a class="story-link" href="shortStories/pages/{slug}.html">View full entry</a>',
			'        </article>',
		])

	return "\n\n".join(output)


def build_satire_markup():
	satires = sorted(SATIRE_ROOT.glob("**/*"), key=lambda path: (sort_key(path.parent), sort_key(path)))
	satires = [
		satire for satire in satires
		if satire.is_file() and not satire.name.startswith("~$")
		and satire.suffix.lower() in {".txt", ".docx"} and satire.stat().st_size
	]
	if not satires:
		return '''        <article class="writing-entry story-preview">
            <p class="entry-label">Satire</p>
            <h3>Coming soon</h3>
            <p>
                This is where satire can live. Add a new text or docx file under
                the satire folder and the page will generate a preview automatically.
            </p>
        </article>'''

	SATIRE_PAGE_ROOT.mkdir(exist_ok=True)
	output = []
	for satire in satires:
		title, body, body_html = story_parts(satire)
		slug = story_slug(satire)
		if satire.parent != SATIRE_ROOT:
			slug = f"{satire.parent.name}-{slug}"
		(SATIRE_PAGE_ROOT / f"{slug}.html").write_text(
			build_satire_page(title, body_html), encoding="utf-8"
		)
		output.extend([
			'        <article class="writing-entry story-preview">',
			f'            <p class="entry-label">Satire</p>',
			f'            <h3>{escape(title)}</h3>',
			f'            <p>{escape(story_excerpt(body))}</p>',
			f'            <a class="story-link" href="satire/pages/{slug}.html">Read the whole piece</a>',
			'        </article>',
		])

	return "\n\n".join(output)


def update_writing_page():
	page = WRITING_PAGE.read_text(encoding="utf-8")
	sections = (
		(r"(?s)(        <!-- POETRY_ENTRIES_START -->\n).*?(\n        <!-- POETRY_ENTRIES_END -->)", build_poetry_markup(), "poetry"),
		(r"(?s)(        <!-- STORY_ENTRIES_START -->\n).*?(\n        <!-- STORY_ENTRIES_END -->)", build_story_markup(), "story"),
		(r"(?s)(        <!-- SATIRE_ENTRIES_START -->\n).*?(\n        <!-- SATIRE_ENTRIES_END -->)", build_satire_markup(), "satire"),
	)
	updated_page = page
	for pattern, markup, section_name in sections:
		updated_page, replacements = re.subn(pattern, rf"\1{markup}\2", updated_page, count=1)
		if replacements != 1:
			raise RuntimeError(f"Could not find the generated {section_name} section in writing/index.html")

	WRITING_PAGE.write_text(updated_page, encoding="utf-8")


def update_blog_pages():
	for page_path, link_target in ((BLOG_PAGE, "pages"), (HOME_PAGE, "blog/pages")):
		page = page_path.read_text(encoding="utf-8")
		pattern = r"(?s)(<!-- BLOG_ENTRIES_START -->).*?(<!-- BLOG_ENTRIES_END -->)"
		markup = build_blog_markup(link_target)
		updated_page, replacements = re.subn(pattern, rf"\1{markup}\2", page, count=1)
		if replacements != 1:
			raise RuntimeError(f"Could not find the generated blog section in {page_path.name}")
		page_path.write_text(updated_page, encoding="utf-8")


if __name__ == "__main__":
	update_writing_page()
	update_blog_pages()
