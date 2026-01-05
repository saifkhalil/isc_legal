#!/usr/bin/env python3
"""
generate_models_overview.py

Scan a Django project and generate a **Project Structure & Model Overviews** Markdown file.
- Lists local apps
- Documents models per app with fields, types, relationships, constraints
- (Optional) Generates a GraphViz .dot ER diagram if requested

USAGE:
  python generate_models_overview.py \
      --project-root /path/to/isc_legal \
      --settings isc_legal.settings \
      --output docs/models_overview.md

Optional:
  --readme README.md               # Insert/replace a section in README
  --section-title "Project Structure & Model Overviews"
  --er-dot docs/models_erd.dot     # Generate a GraphViz .dot file
  --include-third-party            # Include third-party apps as well (default: only local apps)
  --apps accounts cases contract   # Limit to specific app labels
"""
import argparse
import importlib
import inspect
import io
import os
import re
import sys
from datetime import datetime
from typing import List, Optional, Tuple

def _add_sys_path(project_root: Optional[str]):
    if project_root and project_root not in sys.path:
        sys.path.insert(0, project_root)

def _setup_django(settings_module: str):
    os.environ.setdefault("DJANGO_SETTINGS_MODULE", settings_module)
    try:
        import django  # noqa: F401
    except ImportError as e:
        sys.stderr.write("ERROR: Django is not installed in this environment.\n")
        raise
    import django
    django.setup()

def _is_local_app(app_module, project_root: Optional[str]) -> bool:
    try:
        f = inspect.getfile(app_module)
    except TypeError:
        return False
    if not project_root:
        return True
    project_root = os.path.abspath(project_root)
    f = os.path.abspath(f)
    return f.startswith(project_root)

def _fmt_default(val):
    try:
        from django.db.models import NOT_PROVIDED
        if val is NOT_PROVIDED:
            return None
    except Exception:
        pass
    if callable(val):
        return getattr(val, "__name__", str(val))
    if isinstance(val, str):
        return repr(val)
    return str(val)

def _field_extra(field):
    parts = []
    if hasattr(field, "null") and field.null:
        parts.append("null=True")
    if hasattr(field, "blank") and field.blank:
        parts.append("blank=True")
    if getattr(field, "unique", False):
        parts.append("unique=True")
    if getattr(field, "primary_key", False):
        parts.append("primary_key=True")
    if getattr(field, "db_index", False):
        parts.append("db_index=True")
    if getattr(field, "choices", None):
        choices = getattr(field, "choices")
        if choices:
            # Show up to 3 choices
            try:
                preview = ", ".join([repr(c[0]) for c in list(choices)[:3]])
            except Exception:
                preview = "..."
            parts.append(f"choices=[{preview}...]")
    default = getattr(field, "default", None)
    d = _fmt_default(default)
    if d is not None:
        parts.append(f"default={d}")
    help_text = getattr(field, "help_text", "")
    if help_text:
        parts.append(f"help_text={repr(str(help_text))}")
    verbose_name = getattr(field, "verbose_name", "")
    if verbose_name and str(verbose_name) != field.name:
        parts.append(f"verbose_name={repr(str(verbose_name))}")
    return ", ".join(parts) if parts else ""

def _relation_target(field):
    try:
        rel = field.remote_field
        if rel and hasattr(rel, "model"):
            model = rel.model
            # For lazy relations (strings), model may be string; handle both:
            return getattr(model, "_meta", None).label if hasattr(model, "_meta") else str(model)
    except Exception:
        pass
    return None

def _model_constraints(meta):
    out = []
    try:
        if getattr(meta, "unique_together", None):
            out.append(f"unique_together={getattr(meta, 'unique_together')}")
    except Exception:
        pass
    try:
        if getattr(meta, "constraints", None):
            # Summarize constraints
            cs = getattr(meta, "constraints")
            if cs:
                out.append(f"constraints=[{', '.join([c.__class__.__name__ for c in cs])}]")
    except Exception:
        pass
    try:
        if getattr(meta, "indexes", None):
            idxs = getattr(meta, "indexes")
            if idxs:
                out.append(f"indexes={len(idxs)}")
    except Exception:
        pass
    return ", ".join(out) if out else ""

def _guess_use_cases(model_name: str) -> List[str]:
    name = model_name.lower()
    ideas = []
    if "case" in name:
        ideas.append("Track lifecycle and status of legal cases")
        ideas.append("Assign case to responsible staff, link clients and documents")
    if "contract" in name:
        ideas.append("Manage contract drafting, versions, signatures")
        ideas.append("Track parties and renewal/expiration dates")
    if "activity" in name or "log" in name or "event" in name:
        ideas.append("Record user actions for auditing and notifications")
    if "user" in name or "role" in name or "profile" in name:
        ideas.append("Authentication, authorization and role-based access control")
    if not ideas:
        ideas.append("Domain-specific record supporting business workflows")
    return ideas

def generate_overview(settings_module: str,
                      project_root: Optional[str],
                      output: str,
                      include_third_party: bool = False,
                      only_apps: Optional[List[str]] = None,
                      er_dot: Optional[str] = None) -> str:
    _add_sys_path(project_root)
    _setup_django(settings_module)

    from django.apps import apps as django_apps
    from django.db import models as dj_models

    # Determine root to filter local apps
    project_root_abs = os.path.abspath(project_root) if project_root else None

    app_configs = sorted(django_apps.get_app_configs(), key=lambda c: c.label)
    lines = []
    lines.append("# Project Structure & Model Overviews")
    lines.append("")
    lines.append(f"_Generated on {datetime.utcnow().isoformat()}Z_")
    lines.append("")

    # Index of apps
    lines.append("## Apps")
    lines.append("")
    for cfg in app_configs:
        if only_apps and cfg.label not in only_apps:
            continue
        if not include_third_party:
            try:
                mod = importlib.import_module(cfg.name)
            except Exception:
                continue
            if not _is_local_app(mod, project_root_abs):
                continue
        model_count = sum(1 for _ in cfg.get_models())
        lines.append(f"- **{cfg.label}** — {cfg.name} ({model_count} models)")
    lines.append("")

    # Detailed per app
    for cfg in app_configs:
        if only_apps and cfg.label not in only_apps:
            continue
        if not include_third_party:
            try:
                mod = importlib.import_module(cfg.name)
            except Exception:
                continue
            if not _is_local_app(mod, project_root_abs):
                continue

        lines.append("")
        lines.append(f"---\n\n## App: **{cfg.label}**  \n_Module_: `{cfg.name}`")
        app_doc = (importlib.import_module(cfg.name).__doc__ or "").strip()
        if app_doc:
            lines.append(f"> {app_doc}")
        models = list(cfg.get_models())

        if not models:
            lines.append("_No models found in this app._")
            continue

        for m in models:
            meta = m._meta
            lines.append("")
            lines.append(f"### Model: **{meta.object_name}**  \n_Label_: `{meta.label}`")
            if m.__doc__:
                lines.append(f"_Doc_: {m.__doc__.strip()}")

            # Table and inheritance
            try:
                lines.append(f"- **DB Table**: `{meta.db_table}`")
            except Exception:
                pass
            if meta.parents:
                parents = ", ".join([p.__name__ for p in meta.parents.keys()])
                lines.append(f"- **Inherits**: {parents}")

            # Fields
            lines.append("#### Fields")
            for f in meta.get_fields():
                try:
                    ftype = getattr(f, "get_internal_type", lambda: f.__class__.__name__)()
                except Exception:
                    ftype = f.__class__.__name__
                extra = _field_extra(f)
                # Relations
                rel = _relation_target(f)
                if rel:
                    lines.append(f"- `{f.name}`: **{ftype}** → `{rel}`" + (f" ({extra})" if extra else ""))
                else:
                    lines.append(f"- `{f.name}`: **{ftype}**" + (f" ({extra})" if extra else ""))

            # Constraints
            cons = _model_constraints(meta)
            if cons:
                lines.append("#### Constraints/Indexes")
                lines.append(f"- {cons}")

            # Use cases (heuristic)
            ideas = _guess_use_cases(meta.object_name)
            if ideas:
                lines.append("#### Typical Use Cases")
                for idea in ideas:
                    lines.append(f"- {idea}")

    md = "\n".join(lines)

    # Optional ER .dot
    if er_dot:
        try:
            dot = io.StringIO()
            dot.write("digraph ISC_Legal_ERD {\n  rankdir=LR;\n  node [shape=record];\n")
            for cfg in app_configs:
                if only_apps and cfg.label not in only_apps:
                    continue
                if not include_third_party:
                    try:
                        mod = importlib.import_module(cfg.name)
                    except Exception:
                        continue
                    if not _is_local_app(mod, project_root_abs):
                        continue
                for m in cfg.get_models():
                    meta = m._meta
                    node_name = meta.label.replace(".", "_")
                    fields = []
                    for f in meta.get_fields():
                        try:
                            ftype = getattr(f, "get_internal_type", lambda: f.__class__.__name__)()
                        except Exception:
                            ftype = f.__class__.__name__
                        fields.append(f"{f.name}: {ftype}")
                    field_lines = "\\l".join(fields) + "\\l"
                    dot.write(f'  {node_name} [label="{{{meta.object_name}|{field_lines}}}"];\n')
                    # Relations
                    for f in meta.get_fields():
                        rel = _relation_target(f)
                        if rel:
                            src = meta.label.replace(".", "_")
                            dst = rel.replace(".", "_")
                            dot.write(f"  {src} -> {dst} [label=\"{f.name}\"];\n")
            dot.write("}\n")
            with open(er_dot, "w", encoding="utf-8") as fh:
                fh.write(dot.getvalue())
        except Exception as e:
            sys.stderr.write(f"WARNING: Failed to write ER .dot file: {e}\n")

    # Write output
    with open(output, "w", encoding="utf-8") as f:
        f.write(md)
    return output

def _update_readme(readme_path: str, section_title: str, new_md_path: str):
    with open(new_md_path, "r", encoding="utf-8") as f:
        new_md = f.read().strip()

    section_re = re.compile(rf"^##\s*{re.escape(section_title)}\s*$", re.IGNORECASE | re.MULTILINE)
    with open(readme_path, "r", encoding="utf-8") as f:
        content = f.read()

    if section_re.search(content):
        # Replace existing section content until next H2 or EOF
        parts = section_re.split(content, maxsplit=1)
        head = parts[0]
        rest = content[len(head):]
        # Find next H2 after the first match
        next_h2 = re.search(r"^\s*##\s+.+$", rest, flags=re.MULTILINE)
        if next_h2:
            tail = rest[next_h2.start():]
            updated = head + f"## {section_title}\n\n" + new_md + "\n\n" + tail
        else:
            updated = head + f"## {section_title}\n\n" + new_md + "\n"
    else:
        # Append at the end
        if not content.endswith("\n"):
            content += "\n"
        updated = content + f"\n## {section_title}\n\n" + new_md + "\n"

    with open(readme_path, "w", encoding="utf-8") as f:
        f.write(updated)

def main():
    p = argparse.ArgumentParser(description="Generate Project Structure & Model Overviews from a Django project.")
    p.add_argument("--project-root", required=True, help="Path to the Django project root (repo root).")
    p.add_argument("--settings", required=True, help="Django settings module, e.g., isc_legal.settings")
    p.add_argument("--output", default="docs/models_overview.md", help="Markdown output file path.")
    p.add_argument("--readme", default=None, help="If provided, inject/replace a section in README.md")
    p.add_argument("--section-title", default="Project Structure & Model Overviews", help="Section title to insert into README.")
    p.add_argument("--er-dot", default=None, help="Optional GraphViz .dot ER diagram output path.")
    p.add_argument("--include-third-party", action="store_true", help="Include third-party apps too (by default only local apps).")
    p.add_argument("--apps", nargs="*", default=None, help="Limit to specific app labels (e.g., accounts cases contract).")

    args = p.parse_args()

    # Normalize paths
    args.project_root = os.path.abspath(args.project_root)
    args.output = os.path.abspath(args.output)
    if args.readme:
        args.readme = os.path.abspath(args.readme)

    os.makedirs(os.path.dirname(args.output), exist_ok=True)

    out = generate_overview(
        settings_module=args.settings,
        project_root=args.project_root,
        output=args.output,
        include_third_party=args.include_third_party,
        only_apps=args.apps,
        er_dot=args.er_dot,
    )

    print(f"Wrote: {out}")
    if args.readme:
        _update_readme(args.readme, args.section_title, out)
        print(f"Updated README section: {args.section_title}")

if __name__ == "__main__":
    main()
