"""Sphinx extension providing the ``walk-through`` directive."""

import ast
import html
import os
import re

from docutils import nodes
from docutils.parsers.rst import Directive
from docutils.statemachine import StringList
from sphinx.util import logging

__version__ = "0.1.0"

logger = logging.getLogger(__name__)

STEP_START_RE = re.compile(r"^\.\.\s+step::\s+([A-Za-z0-9_-]+)(?:\s+(.+))?$")
HEADING_START_RE = re.compile(r"^\.\.\s+heading::\s+(.+)$")
OPTION_RE = re.compile(
    r"^:(symbol|start-at|start-at-first|start-after|start-after-first|end-at|end-at-first|end-before|end-before-first|emphasize-lines|hide-lines|dim-lines):\s*(.+)$"
)
ANY_OPTION_RE = re.compile(r"^:([A-Za-z0-9_-]+):")
STEP_TOC_ITEM_RE = re.compile(
    r'<li><a class="reference internal" href="#step-[A-Za-z0-9_-]+">.*?<span class="walk-through-numeral">(\d+)</span>.*?</a></li>'
)
STEP_TOC_GROUP_RE = re.compile(
    r'(?:<li><a class="reference internal" href="#step-[A-Za-z0-9_-]+">.*?</a></li>\s*)+'
)
STEP_TOC_NAV_RE = re.compile(r'<span class="walk-through-nav">.*?</span>')
STEP_TOC_SPAN_RE = re.compile(
    r'<span class="walk-through-numeral">(\d+)</span><strong class="walk-through-title">(.*?)</strong>'
)
ROLE_TARGET_RE = re.compile(r"^(.+?)\s*<([A-Za-z0-9_-]+)>$")


class step_xref(nodes.Inline, nodes.Element):
    """Pending cross-reference to a walk-through step."""


class walk_through_step_section(nodes.section):
    """Section for a walk-through step, optionally rendered one heading level deeper."""


def _visit_step_section(translator, node):
    if node.get("sublevel"):
        translator.section_level += 1
    translator.visit_section(node)


def _depart_step_section(translator, node):
    translator.depart_section(node)
    if node.get("sublevel"):
        translator.section_level -= 1


def _leading_spaces(line):
    return len(line) - len(line.lstrip(" "))


def _strip_indent(line, amount):
    if not line.strip():
        return ""
    if _leading_spaces(line) >= amount:
        return line[amount:]
    return line.lstrip(" ")


def _contiguous_ranges(indices):
    if not indices:
        return []
    sorted_idx = sorted(indices)
    ranges = []
    start = end = sorted_idx[0]
    for idx in sorted_idx[1:]:
        if idx == end + 1:
            end = idx
        else:
            ranges.append((start, end))
            start = end = idx
    ranges.append((start, end))
    return ranges
def _parse_line_spec(spec):
    lines = set()
    for part in spec.split(","):
        part = part.strip()
        if not part:
            continue
        if "-" in part:
            start_s, end_s = part.split("-", 1)
            lines.update(range(int(start_s), int(end_s) + 1))
        else:
            lines.add(int(part))
    return lines


def _find_symbol_span(source_text, symbol_path):
    tree = ast.parse(source_text)
    parts = symbol_path.split(".")

    def search(body, remaining):
        target = remaining[0]
        for node in body:
            if isinstance(node, (ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)):
                if node.name == target:
                    if len(remaining) == 1:
                        return node.lineno, node.end_lineno
                    return search(node.body, remaining[1:])
        return None

    return search(tree.body, parts)


def _find_lines_matching(lines, needle, start_from=1, end_at=None):
    limit = min(end_at, len(lines)) if end_at is not None else len(lines)
    return [
        lineno
        for lineno in range(start_from, limit + 1)
        if needle in lines[lineno - 1]
    ]


class WalkThroughDirective(Directive):
    has_content = True
    required_arguments = 1
    optional_arguments = 0

    def _parse_steps(self):
        steps = []
        headings = []
        current = None
        current_heading = None
        used_heading_ids = set()

        for idx, raw_line in enumerate(self.content):
            expanded = raw_line.expandtabs(4)
            stripped = expanded.strip()

            heading_match = HEADING_START_RE.match(stripped)
            if heading_match:
                if current is not None:
                    steps.append(current)
                    current = None
                h_title = heading_match.group(1).strip()
                base_slug = nodes.make_id(h_title) or "section"
                slug = base_slug
                suffix = 2
                while slug in used_heading_ids:
                    slug = f"{base_slug}-{suffix}"
                    suffix += 1
                used_heading_ids.add(slug)
                current_heading = {
                    "id": f"heading-{slug}",
                    "title": h_title,
                    "lineno": self.lineno + idx,
                    "steps": [],
                }
                headings.append(current_heading)
                continue

            start_match = STEP_START_RE.match(stripped)
            if start_match:
                if current is not None:
                    steps.append(current)
                name = start_match.group(1)
                title = (start_match.group(2) or name).strip()
                current = {
                    "name": name,
                    "title": title,
                    "options": {},
                    "prose": [],
                    "prose_offset": None,
                    "lineno": self.lineno + idx,
                    "in_options": True,
                    "heading": current_heading,
                }
                continue

            if current is None:
                continue

            if current["in_options"]:
                opt_match = OPTION_RE.match(stripped)
                if opt_match:
                    current["options"][opt_match.group(1)] = opt_match.group(2).strip()
                    continue
                if ANY_OPTION_RE.match(stripped):
                    self.reporter.error(
                        f"WalkThrough step '{current['name']}': unknown option '{stripped}'",
                        line=self.lineno + idx,
                    )
                    continue
                if stripped:
                    current["in_options"] = False

            if not current["in_options"] or not stripped:
                if not stripped and not current["prose"]:
                    continue
                if current["prose_offset"] is None:
                    current["prose_offset"] = idx
                current["prose"].append(_strip_indent(expanded, 4))

        if current is not None:
            steps.append(current)

        for s in steps:
            while s["prose"] and not s["prose"][-1].strip():
                s["prose"].pop()

        return steps, headings

    def _find_unique_line(
        self, step, opt_name, lines, needle, start_from, end_at, allow_multiple=False
    ):
        matches = _find_lines_matching(
            lines, needle, start_from=start_from, end_at=end_at
        )
        if not matches:
            self.reporter.error(
                f"WalkThrough step '{step['name']}': {opt_name} '{needle}' not found",
                line=step["lineno"],
            )
            return None
        if len(matches) > 1 and not allow_multiple:
            line_list = ", ".join(str(n) for n in matches)
            self.reporter.error(
                f"WalkThrough step '{step['name']}': ambiguous {opt_name} '{needle}' (matches lines {line_list})",
                line=step["lineno"],
            )
            return None
        return matches[0]

    def _resolve_step_span(self, step, lines, source_text):
        opts = step["options"]
        lineno = step["lineno"]
        total_lines = len(lines)

        bound_start = 1
        bound_end = total_lines

        if "symbol" in opts:
            span = _find_symbol_span(source_text, opts["symbol"])
            if span is None:
                self.reporter.error(
                    f"WalkThrough step '{step['name']}': symbol '{opts['symbol']}' not found",
                    line=lineno,
                )
                return None
            bound_start, bound_end = span

        start_line = bound_start
        for opt_name, allow_multiple, is_after in (
            ("start-at", False, False),
            ("start-at-first", True, False),
            ("start-after", False, True),
            ("start-after-first", True, True),
        ):
            if opt_name in opts:
                found = self._find_unique_line(
                    step,
                    opt_name,
                    lines,
                    opts[opt_name],
                    bound_start,
                    bound_end,
                    allow_multiple=allow_multiple,
                )
                if found is None:
                    return None
                start_line = min(found + 1, bound_end) if is_after else found
                break

        end_line = bound_end
        for opt_name, allow_multiple, is_before in (
            ("end-at", False, False),
            ("end-at-first", True, False),
            ("end-before", False, True),
            ("end-before-first", True, True),
        ):
            if opt_name in opts:
                search_start = start_line + 1 if is_before else start_line
                found = self._find_unique_line(
                    step,
                    opt_name,
                    lines,
                    opts[opt_name],
                    search_start,
                    bound_end,
                    allow_multiple=allow_multiple,
                )
                if found is None:
                    return None
                end_line = max(start_line, found - 1) if is_before else found
                break

        return start_line, end_line

    def _make_heading_node(self, heading):
        section = nodes.section(
            ids=[heading["id"]],
            classes=["walk-through-heading"],
        )
        title_node = nodes.title(classes=["walk-through-heading-title"])
        inlines, _ = self.state.inline_text(heading["title"], heading["lineno"])
        title_node.extend(inlines)
        section += title_node
        return section

    def _make_step_header(self, step, step_num, prev_name, next_name, sublevel=False):
        name = step["name"]

        section = walk_through_step_section(
            ids=[f"step-{name}"],
            classes=["walk-through-step", "walk-through-item", f"walk-through-step-{name}"],
            sublevel=sublevel,
        )
        title_node = nodes.title(classes=["walk-through-step-title", "walk-through-step-header"])
        title_node += nodes.inline(text=str(step_num), classes=["walk-through-numeral"])
        title_strong = nodes.strong(classes=["walk-through-title"])
        inlines, _ = self.state.inline_text(step["title"], step["lineno"])
        title_strong.extend(inlines)
        title_node += title_strong

        nav = nodes.inline(classes=["walk-through-nav"])
        nav_parts = []
        if prev_name is not None:
            nav_parts.append(nodes.reference("", "Previous", refid=f"step-{prev_name}"))
        if next_name is not None:
            nav_parts.append(nodes.reference("", "Next", refid=f"step-{next_name}"))

        for i, ref in enumerate(nav_parts):
            if i > 0:
                nav += nodes.Text(" · ")
            nav += ref

        if nav_parts:
            title_node += nav

        section += title_node
        return section

    def _make_prose_node(self, step):
        if not step["prose"]:
            return None
        prose_box = nodes.container(
            classes=[
                "walk-through-prose",
                "walk-through-item",
                f"walk-through-step-{step['name']}",
            ]
        )
        source, offset = self.state_machine.get_source_and_line(step["prose_offset"])
        self.state.nested_parse(
            StringList(step["prose"], source=source),
            self.content_offset + offset,
            prose_box,
        )
        return prose_box

    def run(self):
        env = self.state.document.settings.env
        rel_filename, filename = env.relfn2path(self.arguments[0])
        env.note_dependency(filename)

        try:
            with open(filename, "r", encoding="utf-8") as f:
                source_text = f.read()
        except OSError as exc:
            return [
                self.state_machine.reporter.error(
                    f"Cannot read walk-through source '{rel_filename}': {exc}",
                    line=self.lineno,
                )
            ]

        lines = source_text.splitlines()
        total_lines = len(lines)

        steps, headings = self._parse_steps()
        seen_names = set()
        valid_steps = []

        for s in steps:
            name = s["name"]
            if name in seen_names:
                self.reporter.warning(
                    f"Duplicate walk-through step: {name}",
                    line=s["lineno"],
                )
                continue
            seen_names.add(name)
            span = self._resolve_step_span(s, lines, source_text)
            if span is None:
                continue
            s["start"], s["end"] = span
            s["step_index"] = len(valid_steps)
            s["hl_abs"] = set()
            if "emphasize-lines" in s["options"]:
                try:
                    rel_lines = _parse_line_spec(s["options"]["emphasize-lines"])
                    s["hl_abs"] = {s["start"] + n - 1 for n in rel_lines}
                except ValueError:
                    self.reporter.warning(
                        f"WalkThrough step '{name}': invalid emphasize-lines '{s['options']['emphasize-lines']}'",
                        line=s["lineno"],
                    )
            s["hide_abs"] = set()
            if "hide-lines" in s["options"]:
                try:
                    rel_lines = _parse_line_spec(s["options"]["hide-lines"])
                    s["hide_abs"] = {s["start"] + n - 1 for n in rel_lines}
                except ValueError:
                    self.reporter.warning(
                        f"WalkThrough step '{name}': invalid hide-lines '{s['options']['hide-lines']}'",
                        line=s["lineno"],
                    )
            s["dim_abs"] = set()
            if "dim-lines" in s["options"]:
                try:
                    rel_lines = _parse_line_spec(s["options"]["dim-lines"])
                    s["dim_abs"] = {s["start"] + n - 1 for n in rel_lines}
                except ValueError:
                    self.reporter.warning(
                        f"WalkThrough step '{name}': invalid dim-lines '{s['options']['dim-lines']}'",
                        line=s["lineno"],
                    )
            valid_steps.append(s)
            if s.get("heading") is not None:
                s["heading"]["steps"].append(s["name"])

        for h in headings:
            if not h["steps"]:
                self.reporter.warning(
                    f"WalkThrough heading '{h['title']}' has no steps",
                    line=h["lineno"],
                )

        has_headings = any(h["steps"] for h in headings)
        first_step_of_heading = {}
        for h in headings:
            if h["steps"]:
                first_step_of_heading.setdefault(h["steps"][0], []).append(h)

        ordered_names = [s["name"] for s in valid_steps]
        if not hasattr(env, "walk_through_steps"):
            env.walk_through_steps = {}
        env.walk_through_steps[env.docname] = {
            s["name"]: {
                "num": s["step_index"] + 1,
                "title": s["title"],
                "title_nodes": [
                    node.deepcopy()
                    for node in self.state.inline_text(s["title"], s["lineno"])[0]
                ],
            }
            for s in valid_steps
        }
        if not hasattr(env, "walk_through_headings"):
            env.walk_through_headings = {}
        env.walk_through_headings[env.docname] = [
            {
                "id": h["id"],
                "title": h["title"],
                "first_step": h["steps"][0],
                "steps": list(h["steps"]),
            }
            for h in headings
            if h["steps"]
        ]
        steps_by_start = {}
        for s in valid_steps:
            steps_by_start.setdefault(s["start"], []).append(s)

        boundaries = {1, total_lines + 1}
        for s in valid_steps:
            boundaries.add(s["start"])
            boundaries.add(s["end"] + 1)
        sorted_bounds = sorted(boundaries)

        output = []

        if ordered_names:
            start_bar = nodes.paragraph(classes=["walk-through-start"])
            start_bar += nodes.reference(
                "", "Start walk-through", refid=f"step-{ordered_names[0]}"
            )
            output.append(start_bar)

        for i in range(len(sorted_bounds) - 1):
            seg_start = sorted_bounds[i]
            seg_end = sorted_bounds[i + 1] - 1
            if seg_start > total_lines:
                break

            for s in steps_by_start.get(seg_start, []):
                step_idx = s["step_index"]
                prev_name = ordered_names[step_idx - 1] if step_idx > 0 else None
                next_name = (
                    ordered_names[step_idx + 1]
                    if step_idx + 1 < len(ordered_names)
                    else None
                )
                output.append(
                    self._make_step_header(s, step_idx + 1, prev_name, next_name)
                )
                prose_node = self._make_prose_node(s)
                if prose_node is not None:
                    output.append(prose_node)

            seg_lines = lines[seg_start - 1 : seg_end]
            actual_start = seg_start
            while seg_lines and not seg_lines[0].strip():
                seg_lines.pop(0)
                actual_start += 1
            while seg_lines and not seg_lines[-1].strip():
                seg_lines.pop()

            if seg_lines:
                actual_end = actual_start + len(seg_lines) - 1
                active_steps = [
                    s
                    for s in valid_steps
                    if s["start"] <= seg_start and seg_end <= s["end"]
                ]
                step_classes = [f"walk-through-step-{s['name']}" for s in active_steps]
                hl_lines = sorted(
                    {
                        abs_line - actual_start + 1
                        for s in active_steps
                        for abs_line in s["hl_abs"]
                        if actual_start <= abs_line <= actual_end
                    }
                )
                hl_idx_map = {ln: idx for idx, ln in enumerate(hl_lines)}
                hl_classes = [
                    f"walk-through-hl-{s['name']}-{hl_idx_map[abs_line - actual_start + 1]}"
                    for s in active_steps
                    for abs_line in sorted(s["hl_abs"])
                    if actual_start <= abs_line <= actual_end
                ]
                hide_classes = []
                for s in active_steps:
                    hidden_idxs = [
                        abs_line - actual_start
                        for abs_line in s["hide_abs"]
                        if actual_start <= abs_line <= actual_end
                    ]
                    for r_start, r_end in _contiguous_ranges(hidden_idxs):
                        hide_classes.append(
                            f"walk-through-hide-{s['name']}-{r_start}-{r_end}"
                        )
                    dim_idxs = [
                        abs_line - actual_start
                        for abs_line in s["dim_abs"]
                        if actual_start <= abs_line <= actual_end
                    ]
                    for r_start, r_end in _contiguous_ranges(dim_idxs):
                        hide_classes.append(
                            f"walk-through-dim-{s['name']}-{r_start}-{r_end}"
                        )
                code_text = "\n".join(seg_lines)
                code_node = nodes.literal_block(
                    code_text,
                    code_text,
                    language="python",
                    classes=["walk-through-code", "walk-through-item"]
                    + step_classes
                    + hl_classes
                    + hide_classes,
                )
                code_node["linenos"] = True
                highlight_args = {"linenostart": actual_start}
                if hl_lines:
                    highlight_args["hl_lines"] = hl_lines
                code_node["highlight_args"] = highlight_args
                output.append(code_node)

        return output


def _step_role(name, rawtext, text, lineno, inliner, options=None, content=None):
    match = ROLE_TARGET_RE.match(text.strip())
    if match:
        label, target = match.group(1).strip(), match.group(2)
        has_explicit_label = True
    else:
        label, target = text.strip(), text.strip()
        has_explicit_label = False

    node = step_xref(
        rawtext,
        target=target,
        label=label,
        has_explicit_label=has_explicit_label,
    )
    node.line = lineno
    return [node], []


def _purge_walk_through_steps(app, env, docname):
    if hasattr(env, "walk_through_steps"):
        env.walk_through_steps.pop(docname, None)
    if hasattr(env, "walk_through_headings"):
        env.walk_through_headings.pop(docname, None)


def _resolve_step_xrefs(app, doctree, fromdocname):
    steps_by_doc = getattr(app.env, "walk_through_steps", {})
    for node in doctree.findall(step_xref):
        target = node["target"]
        found = None
        target_doc = None
        if target in steps_by_doc.get(fromdocname, {}):
            found = steps_by_doc[fromdocname][target]
            target_doc = fromdocname
        else:
            for docname, doc_steps in steps_by_doc.items():
                if target in doc_steps:
                    found = doc_steps[target]
                    target_doc = docname
                    break

        if found is None:
            logger.warning(
                "Unknown walk-through step '%s'",
                target,
                location=node,
            )
            node.replace_self(nodes.literal(node["label"], node["label"]))
            continue

        ref = nodes.reference("", "", classes=["walk-through-step-ref"])
        if target_doc == fromdocname:
            ref["refid"] = f"step-{target}"
        else:
            ref["refuri"] = (
                app.builder.get_relative_uri(fromdocname, target_doc)
                + f"#step-{target}"
            )

        if node["has_explicit_label"]:
            ref += nodes.Text(node["label"])
        else:
            ref.extend(n.deepcopy() for n in found["title_nodes"])

        node.replace_self(ref)


def _add_static_path(app):
    static_dir = os.path.join(os.path.dirname(__file__), "static")
    if static_dir not in app.config.html_static_path:
        app.config.html_static_path.append(static_dir)


HEADING_TOC_ITEM_RE = re.compile(
    r'<li>(<a class="reference internal" href="#(heading-[A-Za-z0-9_-]+)">.*?</a>)</li>'
)
WALK_THROUGH_TOC_GROUP_RE = re.compile(
    r'(?:<li><a class="reference internal" href="#(?:step|heading)-[A-Za-z0-9_-]+">.*?</a></li>\s*)+'
)


def _sort_walk_through_toc(app, pagename, templatename, context, doctree):
    toc = context.get("toc")
    if not toc or ("#step-" not in toc and "#heading-" not in toc):
        return

    headings = []
    if app is not None and hasattr(app, "env"):
        headings = getattr(app.env, "walk_through_headings", {}).get(pagename, [])

    if headings:
        step_lis = {}
        for m in STEP_TOC_ITEM_RE.finditer(toc):
            href_m = re.search(r'href="#step-([A-Za-z0-9_-]+)"', m.group(0))
            if href_m:
                cleaned = STEP_TOC_SPAN_RE.sub(
                    r"\1. \2", STEP_TOC_NAV_RE.sub("", m.group(0))
                )
                step_lis[href_m.group(1)] = cleaned

        def rebuild_group(match):
            parts = []
            for h in headings:
                children = [step_lis[s] for s in h["steps"] if s in step_lis]
                label = html.escape(h["title"])
                anchor = f'<a class="reference internal" href="#step-{h["first_step"]}">{label}</a>'
                if children:
                    parts.append(
                        f"<li>{anchor}<ul>\n" + "\n".join(children) + "\n</ul></li>"
                    )
                else:
                    parts.append(f"<li>{anchor}</li>")
            return "\n".join(parts) if parts else match.group(0)

        context["toc"] = WALK_THROUGH_TOC_GROUP_RE.sub(rebuild_group, toc)
        return

    def sort_group(match):
        lis = list(STEP_TOC_ITEM_RE.finditer(match.group(0)))
        if not lis:
            return match.group(0)
        sorted_lis = sorted(lis, key=lambda m: int(m.group(1)))
        cleaned = [
            STEP_TOC_SPAN_RE.sub(r"\1. \2", STEP_TOC_NAV_RE.sub("", m.group(0)))
            for m in sorted_lis
        ]
        return "\n".join(cleaned)

    context["toc"] = STEP_TOC_GROUP_RE.sub(sort_group, toc)


def setup(app):
    app.add_node(
        walk_through_step_section,
        html=(_visit_step_section, _depart_step_section),
    )
    app.add_directive("walk-through", WalkThroughDirective)
    app.add_role("step", _step_role)
    app.connect("env-purge-doc", _purge_walk_through_steps)
    app.connect("doctree-resolved", _resolve_step_xrefs)
    app.connect("builder-inited", _add_static_path)
    app.add_css_file("walk-through.css")
    app.add_js_file("walk-through.js")
    app.connect("html-page-context", _sort_walk_through_toc)
    return {
        "version": __version__,
        "parallel_read_safe": True,
        "parallel_write_safe": True,
    }
