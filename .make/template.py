#!/usr/bin/env python

import glob
import os

import jinja2
import yaml
import subprocess

def latex_escape(value):
    """Escape LaTeX special characters in string values."""
    if not isinstance(value, str):
        return value
    # Order matters: & is the most common offender in bibliographic data
    replacements = [
        ('&', r'\&'),
        ('%', r'\%'),
        ('#', r'\#'),
        ('_', r'\_'),
    ]
    for old, new in replacements:
        value = value.replace(old, new)
    return value


j_envs = {
    "html": jinja2.Environment(
        block_start_string="<jblock",
        block_end_string="/>",
        variable_start_string="<jvar",
        variable_end_string="/>",
        comment_start_string="<!--",
        comment_end_string="-->",
        trim_blocks=True,
        autoescape=False,
        loader=jinja2.FileSystemLoader(os.path.abspath(".")),
    ),
    "tex": jinja2.Environment(
        block_start_string="\\jblock{",
        block_end_string="}",
        variable_start_string="\\jvar{",
        variable_end_string="}",
        comment_start_string="\\#{",
        comment_end_string="}",
        line_statement_prefix="%%",
        line_comment_prefix="%#",
        trim_blocks=True,
        autoescape=False,
        finalize=latex_escape,
        loader=jinja2.FileSystemLoader(os.path.abspath(".")),
    ),
    "txt": jinja2.Environment(
        block_start_string="{%",
        block_end_string="%}",
        variable_start_string="{{",
        variable_end_string="}}",
        comment_start_string="{#",
        comment_end_string="#}",
        trim_blocks=True,
        autoescape=False,
        loader=jinja2.FileSystemLoader(os.path.abspath(".")),
    ),
}



if os.path.isdir("src/assets"):
    subprocess.run(["cp", "-rf", "src/assets", os.environ["BUILD_DIR"]], check=False)

def deep_merge(a, b):
    """Recursively merge dict b into dict a. b wins on conflicts."""
    if not isinstance(a, dict) or not isinstance(b, dict):
        return b
    out = dict(a)
    for k, v in b.items():
        if k in out and isinstance(out[k], dict) and isinstance(v, dict):
            out[k] = deep_merge(out[k], v)
        else:
            out[k] = v
    return out


def load_yaml(path):
    with open(path, "r", encoding="utf-8") as fd:
        return yaml.safe_load(fd) or {}


# Collect configs in two supported layouts:
# 1) src/langs/<lang>.yml
# 2) src/langs/<lang>/*.yml
# 3) src/langs/<lang>_<section>.yml (optional)
configs = sorted(glob.glob("src/langs/*.yml")) + sorted(glob.glob("src/langs/*/*.yml"))

by_lang = {}
for config in configs:
    parts = config.split(os.path.sep)

    # Layout: src/langs/it/personal.yml
    if len(parts) >= 3 and parts[-2] != "langs":
        lang = parts[-2]
        data = load_yaml(config)
        by_lang.setdefault(lang, {})
        by_lang[lang] = deep_merge(by_lang[lang], data)
        continue

    # Layout: src/langs/it_personal.yml
    filename = os.path.splitext(parts[-1])[0]
    if "_" in filename:
        lang, _section = filename.split("_", 1)
        data = load_yaml(config)
        by_lang.setdefault(lang, {})
        by_lang[lang] = deep_merge(by_lang[lang], data)
    else:
        lang = filename
        data = load_yaml(config)
        by_lang.setdefault(lang, {})
        # Merge root-level single-file config under a reserved key or directly merge:
        by_lang[lang] = deep_merge(by_lang[lang], data)

# Render
for lang, cfg in by_lang.items():
    CONFIG_LANG = cfg

    for template in glob.glob("src/templates/*.j2"):
        t_format = template.split(".")[-2]
        if t_format not in j_envs:
            print(f"template format {t_format} not supported")
            continue

        t_name = template.split(os.path.sep)[-1].split(f".{t_format}")[0]
        j_envs[t_format].get_template(template).stream(CONFIG_LANG).dump(
            f"{os.environ['BUILD_DIR']}/templates/{t_name}_{lang}.{t_format}"
        )
