"""Serveur LSP minimal pour Gran v3.0 (`gran lsp`).

Protocole JSON-RPC 2.0 sur stdin/stdout réutilisant `gran_v3.exe --lsp-info`
(v3_frontend + v3_types_mono) pour fournir :
  - diagnostics en direct (`textDocument/publishDiagnostics`)
  - hover avec type / signature inférée (`textDocument/hover`)
  - go-to-definition (`textDocument/definition`)
"""
from __future__ import annotations

import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple


class GranLspState:
    def __init__(self, compiler_path: Path):
        self.compiler = compiler_path
        self.docs: Dict[str, str] = {}
        self.defs: Dict[str, List[Dict[str, Any]]] = {}
        self.refs: Dict[str, List[Dict[str, Any]]] = {}

    def analyze(self, uri: str, text: str) -> List[Dict[str, Any]]:
        self.docs[uri] = text
        defs: List[Dict[str, Any]] = []
        refs: List[Dict[str, Any]] = []
        diags: List[Dict[str, Any]] = []

        with tempfile.NamedTemporaryFile(
            suffix=".gran", mode="w", encoding="utf-8", delete=False
        ) as f:
            f.write(text)
            tmp_path = Path(f.name)

        try:
            res = subprocess.run(
                [str(self.compiler), str(tmp_path), "--lsp-info"],
                capture_output=True,
                encoding="utf-8",
                errors="replace",
                timeout=15,
            )
            lines = (res.stdout or "").splitlines()
            pending_err: Optional[str] = None
            for ln in lines:
                if ln.startswith("error: "):
                    pending_err = ln[7:].strip()
                elif ln.strip().startswith("--> ") and pending_err is not None:
                    # format: --> <file>:<line>:<col>
                    m = re.search(r":(\d+):(\d+)\s*$", ln.strip())
                    if m:
                        lno = max(0, int(m.group(1)) - 1)
                        cno = max(0, int(m.group(2)) - 1)
                    else:
                        lno, cno = 0, 0
                    diags.append({
                        "range": {
                            "start": {"line": lno, "character": cno},
                            "end": {"line": lno, "character": cno + 4},
                        },
                        "severity": 1,
                        "source": "gran-v3",
                        "message": pending_err,
                    })
                    pending_err = None
                elif ln.startswith("DEF|"):
                    parts = ln.split("|", 5)
                    if len(parts) == 6:
                        defs.append({
                            "kind": parts[1],
                            "name": parts[2],
                            "line": max(0, int(parts[3]) - 1),
                            "col": max(0, int(parts[4]) - 1),
                            "detail": parts[5],
                        })
                elif ln.startswith("REF|"):
                    parts = ln.split("|", 4)
                    if len(parts) == 5:
                        refs.append({
                            "name": parts[1],
                            "line": max(0, int(parts[2]) - 1),
                            "col": max(0, int(parts[3]) - 1),
                            "type": parts[4],
                        })
        finally:
            tmp_path.unlink(missing_ok=True)

        self.defs[uri] = defs
        self.refs[uri] = refs
        return diags

    def _word_at(self, uri: str, line: int, char: int) -> Optional[str]:
        text = self.docs.get(uri, "")
        lines = text.splitlines()
        if line < 0 or line >= len(lines):
            return None
        row = lines[line]
        if not row:
            return None
        idx = min(max(0, char), len(row) - 1)
        if not (row[idx].isalnum() or row[idx] == "_"):
            if idx > 0 and (row[idx - 1].isalnum() or row[idx - 1] == "_"):
                idx -= 1
            else:
                return None
        st = idx
        while st > 0 and (row[st - 1].isalnum() or row[st - 1] == "_"):
            st -= 1
        ed = idx + 1
        while ed < len(row) and (row[ed].isalnum() or row[ed] == "_"):
            ed += 1
        return row[st:ed]

    def hover(self, uri: str, line: int, char: int) -> Optional[Dict[str, Any]]:
        word = self._word_at(uri, line, char)
        if not word:
            return None
        for d in self.defs.get(uri, []):
            if d["name"] == word:
                return {
                    "contents": {
                        "kind": "markdown",
                        "value": f"```gran\n{d['detail']}\n```",
                    }
                }
        for r in self.refs.get(uri, []):
            if r["name"] == word and r["line"] == line:
                return {
                    "contents": {
                        "kind": "markdown",
                        "value": f"```gran\n{word}: {r['type']}\n```",
                    }
                }
        return None

    def definition(self, uri: str, line: int, char: int) -> Optional[Dict[str, Any]]:
        word = self._word_at(uri, line, char)
        if not word:
            return None
        for d in self.defs.get(uri, []):
            if d["name"] == word:
                return {
                    "uri": uri,
                    "range": {
                        "start": {"line": d["line"], "character": d["col"]},
                        "end": {"line": d["line"], "character": d["col"] + len(word)},
                    },
                }
        return None


def _read_message(stream) -> Optional[Dict[str, Any]]:
    content_length = 0
    while True:
        raw = stream.readline()
        if not raw:
            return None
        line = raw.decode("ascii", errors="replace").strip()
        if line == "":
            break
        if line.lower().startswith("content-length:"):
            content_length = int(line.split(":", 1)[1].strip())
    if content_length <= 0:
        return None
    body = stream.read(content_length)
    if not body:
        return None
    return json.loads(body.decode("utf-8"))


def _write_message(stream, payload: Dict[str, Any]) -> None:
    raw = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    header = f"Content-Length: {len(raw)}\r\n\r\n".encode("ascii")
    stream.write(header + raw)
    stream.flush()


def run_lsp_stdio(compiler_path: Path) -> int:
    state = GranLspState(compiler_path)
    in_s = sys.stdin.buffer
    out_s = sys.stdout.buffer

    while True:
        msg = _read_message(in_s)
        if msg is None:
            break
        method = msg.get("method")
        req_id = msg.get("id")
        params = msg.get("params") or {}

        if method == "initialize":
            _write_message(out_s, {
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {
                    "capabilities": {
                        "textDocumentSync": 1,
                        "hoverProvider": True,
                        "definitionProvider": True,
                    },
                    "serverInfo": {"name": "gran-lsp", "version": "3.0.0"},
                },
            })
        elif method == "shutdown":
            _write_message(out_s, {"jsonrpc": "2.0", "id": req_id, "result": None})
        elif method == "exit":
            break
        elif method == "textDocument/didOpen":
            td = params.get("textDocument", {})
            uri = td.get("uri", "")
            text = td.get("text", "")
            diags = state.analyze(uri, text)
            _write_message(out_s, {
                "jsonrpc": "2.0",
                "method": "textDocument/publishDiagnostics",
                "params": {"uri": uri, "diagnostics": diags},
            })
        elif method == "textDocument/didChange":
            td = params.get("textDocument", {})
            uri = td.get("uri", "")
            changes = params.get("contentChanges", [])
            if changes:
                text = changes[-1].get("text", "")
                diags = state.analyze(uri, text)
                _write_message(out_s, {
                    "jsonrpc": "2.0",
                    "method": "textDocument/publishDiagnostics",
                    "params": {"uri": uri, "diagnostics": diags},
                })
        elif method == "textDocument/hover":
            td = params.get("textDocument", {})
            pos = params.get("position", {})
            res = state.hover(td.get("uri", ""), pos.get("line", 0), pos.get("character", 0))
            _write_message(out_s, {"jsonrpc": "2.0", "id": req_id, "result": res})
        elif method == "textDocument/definition":
            td = params.get("textDocument", {})
            pos = params.get("position", {})
            res = state.definition(td.get("uri", ""), pos.get("line", 0), pos.get("character", 0))
            _write_message(out_s, {"jsonrpc": "2.0", "id": req_id, "result": res})
        elif req_id is not None:
            _write_message(out_s, {"jsonrpc": "2.0", "id": req_id, "result": None})
    return 0
