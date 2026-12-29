#!/usr/bin/env python3
"""Compare the package versions quoted in the reference files with the registries.

    python3 tools/registry-versions.py        exit 0: all current; 1: some differ; 2: something was not checked

Prints one line per package. It changes nothing: a new major or minor version may also change what the text around
the number says, so a person or /dimi:refresh-harness edits the file. Add a row here when a file quotes a new package.
Repository tooling, not shipped with the plugin.
"""
import json
import re
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

SKILLS = Path(__file__).resolve().parent.parent / "plugins" / "dimi" / "skills"
FRAMEWORKS = "harness-reference/references/frameworks.md"
WCAG = "accessibility-audit/references/wcag.md"
# file, start of the table row, regex whose group 1 is the quoted version, registry, package
QUOTED = [
    (FRAMEWORKS, "| Microsoft Agent Framework | Python", r"Python ([\d.]+\d)(?![\w.])", "pypi", "agent-framework"),
    (FRAMEWORKS, "| Microsoft Agent Framework | Python", r"\.NET ([\d.]+\d)(?![\w.])", "nuget", "microsoft.agents.ai"),
    (FRAMEWORKS, "| Semantic Kernel |", r"Python ([\d.]+\d)(?![\w.])", "pypi", "semantic-kernel"),
    (FRAMEWORKS, "| Semantic Kernel |", r"\.NET ([\d.]+\d)(?![\w.])", "nuget", "microsoft.semantickernel"),
    (FRAMEWORKS, "| AG2 ", r"\| ([\d.]+\d)(?![\w.]) \|", "pypi", "ag2"),
    (FRAMEWORKS, "| Google ADK | Python", r"Python ([\d.]+\d)(?![\w.])", "pypi", "google-adk"),
    (FRAMEWORKS, "| Google ADK | Python", r"TS ([\d.]+\d)(?![\w.])", "npm", "@google/adk"),
    (FRAMEWORKS, "| Google ADK | Python", r"Go ([\d.]+\d)(?![\w.])", "go", "google.golang.org/adk/v2"),
    (FRAMEWORKS, "| Google ADK | Python", r"Java ([\d.]+\d)(?![\w.])", "maven", "com/google/adk/google-adk"),
    (FRAMEWORKS, "| Google ADK | Python", r"Kotlin ([\d.]+\d)(?![\w.])", "maven", "com/google/adk/google-adk-kotlin-core-jvm"),
    (FRAMEWORKS, "| AutoGen |", r"\| ([\d.]+\d)(?![\w.])", "pypi", "autogen-agentchat"),
    (FRAMEWORKS, "| [Letta]", r"\| ([\d.]+\d)(?![\w.])", "pypi", "letta"),
    (FRAMEWORKS, "| OpenAI Agents SDK | Python", r"Python ([\d.]+\d)(?![\w.])", "pypi", "openai-agents"),
    (FRAMEWORKS, "| OpenAI Agents SDK | Python", r"JS ([\d.]+\d)(?![\w.])", "npm", "@openai/agents"),
    (FRAMEWORKS, "| LangChain and LangGraph | Python", r"langchain ([\d.]+\d)(?![\w.])", "pypi", "langchain"),
    (FRAMEWORKS, "| LangChain and LangGraph | Python", r"langgraph ([\d.]+\d)(?![\w.])", "pypi", "langgraph"),
    (FRAMEWORKS, "| CrewAI | Python", r"\| ([\d.]+\d)(?![\w.]) \|", "pypi", "crewai"),
    (FRAMEWORKS, "| Mastra | TypeScript", r"core ([\d.]+\d)(?![\w.])", "npm", "@mastra/core"),
    (FRAMEWORKS, "| [Claude Agent SDK]", r"([\d.]+\d)(?![\w.]) \(Py\)", "pypi", "claude-agent-sdk"),
    (FRAMEWORKS, "| [Claude Agent SDK]", r"([\d.]+\d)(?![\w.]) \(TS\)", "npm", "@anthropic-ai/claude-agent-sdk"),
    (FRAMEWORKS, "| [Pydantic AI]", r"\| ([\d.]+\d)(?![\w.]) \|", "pypi", "pydantic-ai"),
    (FRAMEWORKS, "| [AWS Strands Agents]", r"([\d.]+\d)(?![\w.]) \(Py\)", "pypi", "strands-agents"),
    (FRAMEWORKS, "| [AWS Strands Agents]", r"([\d.]+\d)(?![\w.]) \(TS\)", "npm", "@strands-agents/sdk"),
    (FRAMEWORKS, "| [Vercel AI SDK]", r"\| ([\d.]+\d)(?![\w.]) \|", "npm", "ai"),
    (FRAMEWORKS, "| [LlamaIndex Workflows]", r"workflows ([\d.]+\d)(?![\w.])", "pypi", "llama-index-workflows"),
    (FRAMEWORKS, "| [Haystack]", r"\| ([\d.]+\d)(?![\w.]) \|", "pypi", "haystack-ai"),
    (FRAMEWORKS, "| [Agno]", r"\| ([\d.]+\d)(?![\w.]) \|", "pypi", "agno"),
    (FRAMEWORKS, "| [smolagents]", r"\| ([\d.]+\d)(?![\w.]) \|", "pypi", "smolagents"),
    (FRAMEWORKS, "| [DSPy]", r"\| ([\d.]+\d)(?![\w.]) \|", "pypi", "dspy"),
    (WCAG, "| axe-core |", r"\| ([\d.]+\d)(?![\w.]) \|", "npm", "axe-core"),
    (WCAG, "| @axe-core/playwright |", r"\| ([\d.]+\d)(?![\w.]) \|", "npm", "@axe-core/playwright"),
    (WCAG, "| eslint-plugin-jsx-a11y |", r"\| ([\d.]+\d)(?![\w.]) \|", "npm", "eslint-plugin-jsx-a11y"),
    (WCAG, "| Lighthouse |", r"\| ([\d.]+\d)(?![\w.]) \|", "npm", "lighthouse"),
]


def read(url, accept="*/*"):
    for wait in (3, 10, None):  # Maven Central answers 429 to a few quick requests
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={"Accept": accept}), timeout=30) as r:
                return r.read().decode()
        except urllib.error.HTTPError as e:
            if e.code != 429 or wait is None:
                raise
            time.sleep(wait)


def get(url, accept="application/json"):
    return json.loads(read(url, accept))


def not_yanked(index):
    """PyPI lists yanked releases too. A version counts when at least one of its files is not yanked."""
    kept = " ".join(f["filename"] for f in index["files"] if not f.get("yanked"))
    return [v for v in index["versions"] if re.search(rf"-{re.escape(v)}(?:-|\.tar|\.zip)", kept)]


def latest(registry, package):
    if registry == "npm":
        return get(f"https://registry.npmjs.org/{package}/latest")["version"]
    if registry == "go":
        return get(f"https://proxy.golang.org/{package}/@latest")["Version"].lstrip("v")
    if registry == "maven":
        return re.search(r"<release>([^<]+)", read(f"https://repo1.maven.org/maven2/{package}/maven-metadata.xml")).group(1)
    if registry == "nuget":
        versions = get(f"https://api.nuget.org/v3-flatcontainer/{package}/index.json")["versions"]
    else:
        # The simple index, not /pypi/<package>/json: that answer is many megabytes for packages with many releases.
        versions = not_yanked(get(f"https://pypi.org/simple/{package}/", "application/vnd.pypi.simple.v1+json"))
    stable = [v for v in versions if re.fullmatch(r"\d+(\.\d+)*", v)]
    return max(stable, key=lambda v: [int(n) for n in v.split(".")])


differ = unread = 0
covered = {}
for file, row, pattern, registry, package in QUOTED:
    path = SKILLS / file
    found = [(n, m.group(1)) for n, line in enumerate(path.read_text().splitlines(), 1)
             if line.startswith(row) and (m := re.search(pattern, line))]
    if not found:
        print(f"LOST     {package}: no version found in the row '{row}' of {file}. The row changed: fix it in this script.")
        unread += 1
        continue
    line, quoted = found[0]
    covered.setdefault((file, line), set()).add(quoted)
    try:
        now = latest(registry, package)
    except Exception as e:  # any failure means the same to the reader: not checked
        print(f"UNREAD   {package}: {registry} could not be read ({e})")
        unread += 1
        continue
    same = now == quoted
    differ += not same
    print(f"{'current ' if same else 'DIFFERS '} {package}: {quoted}" + ("" if same else f" in {file}:{line}, {now} in {registry}"))

# A full version number in a framework table that no row above reads would go stale behind a green run.
for n, line in enumerate((SKILLS / FRAMEWORKS).read_text().splitlines(), 1):
    if line.startswith("| "):
        for v in sorted(set(re.findall(r"(?<![\w.])\d+\.\d+\.\d+[\w.]*(?![\w.])", line)) - covered.get((FRAMEWORKS, n), set())):
            print(f"UNLISTED {v} in {FRAMEWORKS}:{n} is not compared with any registry. Add a row to this script.")
            unread += 1

print(f"registry-versions: {len(QUOTED)} checked, {differ} differ, {unread} not read")
sys.exit(2 if unread else 1 if differ else 0)
