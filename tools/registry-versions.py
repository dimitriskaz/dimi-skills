#!/usr/bin/env python3
"""Compare the package versions quoted in the reference files with the registries.

    python3 tools/registry-versions.py        exit 0: all current; 1: some differ; 2: a registry could not be read

Prints one line per package. It changes nothing: a new major or minor version may also change what the text around
the number says, so a person or /dimi:refresh-harness edits the file. Add a row here when a file quotes a new package.
Repository tooling, not shipped with the plugin.
"""
import json
import re
import sys
import urllib.request
from pathlib import Path

SKILLS = Path(__file__).resolve().parent.parent / "plugins" / "dimi" / "skills"
FRAMEWORKS = "harness-reference/references/frameworks.md"
WCAG = "accessibility-audit/references/wcag.md"
# file, start of the table row, regex whose group 1 is the quoted version, registry, package
QUOTED = [
    (FRAMEWORKS, "| Microsoft Agent Framework | Python", r"Python ([\d.]+\d)", "pypi", "agent-framework"),
    (FRAMEWORKS, "| Microsoft Agent Framework | Python", r"\.NET ([\d.]+\d)", "nuget", "microsoft.agents.ai"),
    (FRAMEWORKS, "| Semantic Kernel |", r"Python ([\d.]+\d)", "pypi", "semantic-kernel"),
    (FRAMEWORKS, "| Semantic Kernel |", r"\.NET ([\d.]+\d)", "nuget", "microsoft.semantickernel"),
    (FRAMEWORKS, "| AG2 ", r"\| ([\d.]+\d) \|", "pypi", "ag2"),
    (FRAMEWORKS, "| Google ADK | Python", r"Python ([\d.]+\d)", "pypi", "google-adk"),
    (FRAMEWORKS, "| Google ADK | Python", r"TS ([\d.]+\d)", "npm", "@google/adk"),
    (FRAMEWORKS, "| OpenAI Agents SDK | Python", r"Python ([\d.]+\d)", "pypi", "openai-agents"),
    (FRAMEWORKS, "| OpenAI Agents SDK | Python", r"JS ([\d.]+\d)", "npm", "@openai/agents"),
    (FRAMEWORKS, "| LangChain and LangGraph | Python", r"langchain ([\d.]+\d)", "pypi", "langchain"),
    (FRAMEWORKS, "| LangChain and LangGraph | Python", r"langgraph ([\d.]+\d)", "pypi", "langgraph"),
    (FRAMEWORKS, "| CrewAI | Python", r"\| ([\d.]+\d) \|", "pypi", "crewai"),
    (FRAMEWORKS, "| Mastra | TypeScript", r"core ([\d.]+\d)", "npm", "@mastra/core"),
    (FRAMEWORKS, "| [Claude Agent SDK]", r"([\d.]+\d) \(Py\)", "pypi", "claude-agent-sdk"),
    (FRAMEWORKS, "| [Claude Agent SDK]", r"([\d.]+\d) \(TS\)", "npm", "@anthropic-ai/claude-agent-sdk"),
    (FRAMEWORKS, "| [Pydantic AI]", r"\| ([\d.]+\d) \|", "pypi", "pydantic-ai"),
    (FRAMEWORKS, "| [AWS Strands Agents]", r"([\d.]+\d) \(Py\)", "pypi", "strands-agents"),
    (FRAMEWORKS, "| [AWS Strands Agents]", r"([\d.]+\d) \(TS\)", "npm", "@strands-agents/sdk"),
    (FRAMEWORKS, "| [Vercel AI SDK]", r"\| ([\d.]+\d) \|", "npm", "ai"),
    (FRAMEWORKS, "| [LlamaIndex Workflows]", r"workflows ([\d.]+\d)", "pypi", "llama-index-workflows"),
    (FRAMEWORKS, "| [Haystack]", r"\| ([\d.]+\d) \|", "pypi", "haystack-ai"),
    (FRAMEWORKS, "| [Agno]", r"\| ([\d.]+\d) \|", "pypi", "agno"),
    (FRAMEWORKS, "| [smolagents]", r"\| ([\d.]+\d) \|", "pypi", "smolagents"),
    (FRAMEWORKS, "| [DSPy]", r"\| ([\d.]+\d) \|", "pypi", "dspy"),
    (WCAG, "| axe-core |", r"\| ([\d.]+\d) \|", "npm", "axe-core"),
    (WCAG, "| @axe-core/playwright |", r"\| ([\d.]+\d) \|", "npm", "@axe-core/playwright"),
    (WCAG, "| eslint-plugin-jsx-a11y |", r"\| ([\d.]+\d) \|", "npm", "eslint-plugin-jsx-a11y"),
    (WCAG, "| Lighthouse |", r"\| ([\d.]+\d) \|", "npm", "lighthouse"),
]


def get(url, accept="application/json"):
    with urllib.request.urlopen(urllib.request.Request(url, headers={"Accept": accept}), timeout=30) as r:
        return json.load(r)


def latest(registry, package):
    if registry == "npm":
        return get(f"https://registry.npmjs.org/{package}/latest")["version"]
    if registry == "nuget":
        versions = get(f"https://api.nuget.org/v3-flatcontainer/{package}/index.json")["versions"]
    else:
        # The simple index, not /pypi/<package>/json: that answer is many megabytes for packages with many releases.
        versions = get(f"https://pypi.org/simple/{package}/", "application/vnd.pypi.simple.v1+json")["versions"]
    stable = [v for v in versions if re.fullmatch(r"\d+(\.\d+)*", v)]
    return max(stable, key=lambda v: [int(n) for n in v.split(".")])


differ = unread = 0
for file, row, pattern, registry, package in QUOTED:
    path = SKILLS / file
    found = [(n, m.group(1)) for n, line in enumerate(path.read_text().splitlines(), 1)
             if line.startswith(row) and (m := re.search(pattern, line))]
    if not found:
        print(f"LOST     {package}: no version found in the row '{row}' of {file}. The row changed: fix it in this script.")
        unread += 1
        continue
    line, quoted = found[0]
    try:
        now = latest(registry, package)
    except Exception as e:  # any failure means the same to the reader: not checked
        print(f"UNREAD   {package}: {registry} could not be read ({e})")
        unread += 1
        continue
    same = now == quoted
    differ += not same
    print(f"{'current ' if same else 'DIFFERS '} {package}: {quoted}" + ("" if same else f" in {file}:{line}, {now} in {registry}"))

print(f"registry-versions: {len(QUOTED)} checked, {differ} differ, {unread} not read")
sys.exit(2 if unread else 1 if differ else 0)
