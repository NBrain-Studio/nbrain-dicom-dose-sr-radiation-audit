"""JSON-RPC 2.0 stdio MCP server for nbrain-dicom-dose-sr-radiation-audit."""
from __future__ import annotations

import json
import sys
from .core import audit_ct_dose, audit_cxr_esak

TOOLS = [
    {
        "name": "audit_ct_radiation_drl",
        "description": "Compute ICRP 103 effective dose (mSv) and audit CTDIvol/DLP against SFDA/FANR/GAHAR DRLs",
        "inputSchema": {
            "type": "object",
            "properties": {
                "region": {"type": "string"},
                "age_years": {"type": "number"},
                "ctdi_vol_mgy": {"type": "string"},
                "dlp_mgy_cm": {"type": "string"},
            },
            "required": ["region", "age_years", "ctdi_vol_mgy", "dlp_mgy_cm"],
        },
    },
    {
        "name": "audit_cxr_radiation_drl",
        "description": "Audit Chest X-Ray Entrance Skin Air Kerma (ESAK) against PA/AP/LAT DRLs",
        "inputSchema": {
            "type": "object",
            "properties": {"projection": {"type": "string", "default": "PA"}, "esak_mgy": {"type": "string"}},
            "required": ["esak_mgy"],
        },
    },
]


def handle_request(req: dict) -> dict | None:
    method = req.get("method")
    req_id = req.get("id")
    if method == "initialize":
        return {
            "jsonrpc": "2.0",
            "id": req_id,
            "result": {
                "protocolVersion": "2024-11-05",
                "capabilities": {"tools": {}},
                "serverInfo": {"name": "nbrain-dicom-dose-sr-radiation-audit", "version": "1.0.0"},
            },
        }
    if method == "notifications/initialized":
        return None
    if method == "tools/list":
        return {"jsonrpc": "2.0", "id": req_id, "result": {"tools": TOOLS}}
    if method == "tools/call":
        p = req.get("params", {})
        name = p.get("name")
        args = p.get("arguments", {})
        if name == "audit_ct_radiation_drl":
            out = audit_ct_dose(
                region=args["region"],
                age_years=float(args["age_years"]),
                ctdi_vol_mgy=args["ctdi_vol_mgy"],
                dlp_mgy_cm=args["dlp_mgy_cm"],
            )
        elif name == "audit_cxr_radiation_drl":
            out = audit_cxr_esak(projection=args.get("projection", "PA"), esak_mgy=args["esak_mgy"])
        else:
            return {"jsonrpc": "2.0", "id": req_id, "error": {"code": -32601, "message": f"Unknown tool {name}"}}
        return {"jsonrpc": "2.0", "id": req_id, "result": {"content": [{"type": "text", "text": json.dumps(out)}]}}
    return {"jsonrpc": "2.0", "id": req_id, "error": {"code": -32601, "message": f"Unsupported {method}"}}


def main() -> None:
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        resp = handle_request(json.loads(line))
        if resp is not None:
            sys.stdout.write(json.dumps(resp) + "\n")
            sys.stdout.flush()


if __name__ == "__main__":
    main()
