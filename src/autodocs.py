"""Generate OpenAPI 3 from an installed %CSP.REST UrlMap and dictionary methods."""
import json
import re
from xml.etree import ElementTree as ET


def parameters(path, signature):
    """IRIS FormalSpec lists path arguments in capture order, e.g. id:%Integer."""
    types = {"%Integer": "integer", "%Numeric": "number", "%Float": "number",
             "%Double": "number", "%Boolean": "boolean"}
    result = []
    formals = signature.split(",")
    for i, name in enumerate(re.findall(r"\{(\w+)\}", path)):
        datatype = formals[i].partition(":")[2].split("=")[0].strip() if i < len(formals) else ""
        schema = {"type": types.get(datatype, "string")}
        if datatype == "%Date":
            schema["format"] = "date"
        result.append({"in": "path", "name": name, "required": True, "schema": schema})
    return result


def operation(handler, method, path, metadata, schemas, public):
    signature, comment = metadata
    params = parameters(path, signature)
    lines = []
    for line in comment.splitlines():
        line = line.strip()
        if line.startswith("@query "):
            params.append({**json.loads(line[7:]), "in": "query"})
        elif line:
            lines.append(line)
    # Single-segment warehouse routes use the same names as the MCP tools.
    key = path[1:] if re.fullmatch(r"/\w+", path) else handler
    op = {"operationId": key, "summary": lines[0] if lines else handler,
          "responses": {"200": {"description": "Successful response"}}}
    if len(lines) > 1:
        op["description"] = " ".join(lines[1:])
    if params:
        op["parameters"] = params
    if not public:
        op["responses"]["401"] = {"description": "Missing or invalid HTTP Basic credentials"}
    if handler in schemas:
        model = schemas[handler]
        op["responses"]["200"]["content"] = {"application/json": {"schema": model["response"]}}
        if "body" in model and method in ("post", "put", "patch"):
            op["requestBody"] = {"required": True, "content": {"application/json": {"schema": model["body"]}}}
        if "body" in model or params:
            op["responses"]["400"] = {"description": "Invalid input", "content": {"application/json": {
                "schema": {"type": "object", "required": ["error"], "properties": {"error": {"type": "string"}}}}}}
    return op


def generate(routes, methods, *, title, server=".", prefix="", schemas=None, public=False, readonly=False):
    """Discover explicit Route entries. Only the configured API subtree is documented."""
    spec = {"openapi": "3.0.3", "info": {"title": title, "version": "1.2.0"},
            "servers": [{"url": server}], "paths": {}}
    if not public:
        spec["components"] = {"securitySchemes": {"basicAuth": {"type": "http", "scheme": "basic"}}}
        spec["security"] = [{"basicAuth": []}]
    if readonly:
        spec["info"]["description"] = "Read-only demo. Try a GET request with the example values."
    ids = set()
    for route in ET.fromstring(routes).findall("Route"):
        url = route.attrib["Url"]
        handler = route.attrib["Call"]
        if not url.startswith(prefix + "/"):
            continue
        path = re.sub(r"(?<=/):(\w+)", r"{\1}", url[len(prefix):])
        for verb in route.attrib["Method"].split(","):
            method = verb.strip().lower()
            if readonly and method not in ("get", "head", "options"):
                continue
            op = operation(handler, method, path, methods.get(handler, ("", "")), schemas or {}, public)
            if op["operationId"] in ids:
                op["operationId"] = method + "_" + re.sub(r"\W+", "_", path).strip("_")
            if op["operationId"] in ids or method in spec["paths"].get(path, {}):
                raise ValueError(f"Ambiguous route {method} {path}")
            ids.add(op["operationId"])
            spec["paths"].setdefault(path, {})[method] = op
    return spec
