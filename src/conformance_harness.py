"""Spec-conformance harness for generated SAP Cloud Integration iFlow bundles.

Checks a bundle (scenario.iflw, parameters.propdef, resources) against the
specification that produced it. Standard library only.

    C1  iflw, propdef and XSLT files are well-formed XML            ERROR
    C2  process, sequence-flow, call and message-flow references     ERROR
    C3  channels attach only inside an executable integration process ERROR
    C4  sender/receiver adapters and timer start match the spec      ERROR
    C5  {{parameters}} used are declared; unused are reported        ERROR / WARN
    C6  referenced scripts/mappings exist; shipped ones are used     ERROR
    C7  a BPMN diagram-interchange section is present                WARN

Usage:
    python src/conformance_harness.py <bundle_dir> --ingress HTTPS --target HTTP [--json]
"""
from __future__ import annotations

import argparse
import hashlib
import json
import pathlib
import re
import sys
import xml.etree.ElementTree as ET
from dataclasses import asdict, dataclass, field

BPMN = "http://www.omg.org/spec/BPMN/20100524/MODEL"
IFL = "http://sap.com/xi/content/iflow"
BPMNDI = "http://www.omg.org/spec/BPMN/20100524/DI"

INGRESS = {"IDOC", "HTTPS", "TIMER", "DUAL"}
TARGETS = {"SFTP", "HTTP", "FILE", "PROCESSDIRECT"}

IFLW_NAME = "scenario.iflw"
PROPDEF_NAME = "parameters.propdef"
NON_RESOURCES = {IFLW_NAME, PROPDEF_NAME, "manifest.json"}
XML_RESOURCE_EXT = (".xsl", ".xslt")
ARTIFACT_EXT = (".groovy", ".gsh", ".js", ".xsl", ".xslt", ".mmap")

FLOW_NODE_TAGS = {
    "startEvent", "endEvent", "intermediateCatchEvent", "intermediateThrowEvent",
    "boundaryEvent", "callActivity", "serviceTask", "scriptTask", "task",
    "subProcess", "exclusiveGateway", "parallelGateway", "inclusiveGateway",
    "eventBasedGateway",
}
PLACEHOLDER = re.compile(r"\{\{([A-Za-z0-9_.\-]+)\}\}")


@dataclass
class Finding:
    check: str
    severity: str  # "ERROR" or "WARN"
    message: str


@dataclass
class Bundle:
    iflw: str
    propdef: str
    resources: dict = field(default_factory=dict)  # file name -> text


@dataclass
class Spec:
    ingress: str
    target: str


def _q(ns: str, tag: str) -> str:
    return f"{{{ns}}}{tag}"


def _local(tag: str) -> str:
    return tag.rsplit("}", 1)[-1]


def load_bundle(path) -> Bundle:
    """Load a bundle from a folder: scenario.iflw, parameters.propdef, other files as resources."""
    p = pathlib.Path(path)
    iflw = (p / IFLW_NAME).read_text(encoding="utf-8")
    propdef_path = p / PROPDEF_NAME
    propdef = propdef_path.read_text(encoding="utf-8") if propdef_path.exists() else ""
    resources = {
        f.name: f.read_text(encoding="utf-8", errors="replace")
        for f in sorted(p.iterdir())
        if f.is_file() and f.name not in NON_RESOURCES
    }
    return Bundle(iflw, propdef, resources)


def _props(elem) -> dict:
    """ifl:property key/value pairs in elem's own extensionElements."""
    out = {}
    ext = elem.find(_q(BPMN, "extensionElements"))
    if ext is not None:
        for prop in ext.findall(_q(IFL, "property")):
            out[prop.get("key")] = prop.get("value", "")
    return out


def _all_property_values(root) -> list:
    return [p.get("value", "") for p in root.iter(_q(IFL, "property"))]


# ---------------------------------------------------------------- C1
def check_c1(bundle: Bundle):
    findings, iflw_root, prop_root = [], None, None
    try:
        iflw_root = ET.fromstring(bundle.iflw)
    except ET.ParseError as e:
        findings.append(Finding("C1", "ERROR", f"{IFLW_NAME} is not well-formed: {e}"))
    try:
        prop_root = ET.fromstring(bundle.propdef)
    except ET.ParseError as e:
        findings.append(Finding("C1", "ERROR", f"{PROPDEF_NAME} is not well-formed: {e}"))
    for name, text in bundle.resources.items():
        if name.lower().endswith(XML_RESOURCE_EXT):
            try:
                ET.fromstring(text)
            except ET.ParseError as e:
                findings.append(Finding("C1", "ERROR", f"{name} is not well-formed: {e}"))
    return findings, iflw_root, prop_root


# ---------------------------------------------------------------- model
class Model:
    def __init__(self, root):
        self.root = root
        self.participants = {p.get("id"): p for p in root.iter(_q(BPMN, "participant"))}
        self.message_flows = list(root.iter(_q(BPMN, "messageFlow")))
        self.processes = {p.get("id"): p for p in root.findall(_q(BPMN, "process"))}
        self.node_owner = {}  # flow-node id -> top-level process id
        self.nodes = {}
        self.seq_flows = {}  # id -> (element, owner process id)
        for pid, proc in self.processes.items():
            for el in proc.iter():
                name = _local(el.tag)
                if name in FLOW_NODE_TAGS and el.get("id"):
                    self.node_owner[el.get("id")] = pid
                    self.nodes[el.get("id")] = el
                elif name == "sequenceFlow" and el.get("id"):
                    self.seq_flows[el.get("id")] = (el, pid)

    def is_integration_process(self, pid) -> bool:
        proc = self.processes.get(pid)
        if proc is None:
            return False
        local = _props(proc).get("processType", "") == "directSubProcess"
        return proc.get("isExecutable", "false").lower() == "true" and not local

    def sender_channels(self):
        return [m for m in self.message_flows if m.get("sourceRef") in self.participants]

    def receiver_channels(self):
        return [m for m in self.message_flows if m.get("targetRef") in self.participants]

    def has_timer_start(self) -> bool:
        for nid, el in self.nodes.items():
            if _local(el.tag) == "startEvent" and el.find(_q(BPMN, "timerEventDefinition")) is not None:
                if self.is_integration_process(self.node_owner[nid]):
                    return True
        return False


# ---------------------------------------------------------------- C2
def check_c2(m: Model):
    f = []
    for pid, part in m.participants.items():
        ref = part.get("processRef")
        if ref and ref not in m.processes:
            f.append(Finding("C2", "ERROR", f"participant {pid} references undefined process {ref}"))
    for sid, (sf, owner) in m.seq_flows.items():
        for end in ("sourceRef", "targetRef"):
            ref = sf.get(end)
            if m.node_owner.get(ref) != owner:
                f.append(Finding("C2", "ERROR", f"sequence flow {sid} {end} {ref} does not resolve in {owner}"))
    for nid, el in m.nodes.items():
        for tag in ("incoming", "outgoing"):
            for ref_el in el.findall(_q(BPMN, tag)):
                if (ref_el.text or "").strip() not in m.seq_flows:
                    f.append(Finding("C2", "ERROR", f"{nid} {tag} {ref_el.text} is not a sequence flow"))
        props = _props(el)
        if props.get("activityType") == "ProcessCall":
            target = props.get("processId", "")
            if target not in m.processes:
                f.append(Finding("C2", "ERROR", f"process call {nid} targets undefined process {target}"))
    for mf in m.message_flows:
        for end in ("sourceRef", "targetRef"):
            ref = mf.get(end)
            if ref not in m.participants and ref not in m.nodes:
                f.append(Finding("C2", "ERROR", f"message flow {mf.get('id')} {end} {ref} does not resolve"))
    return f


# ---------------------------------------------------------------- C3
def check_c3(m: Model):
    f = []
    for mf in m.message_flows:
        for end in ("sourceRef", "targetRef"):
            ref = mf.get(end)
            if ref in m.nodes and not m.is_integration_process(m.node_owner[ref]):
                f.append(Finding("C3", "ERROR",
                                 f"channel {mf.get('id')} attaches to {ref} inside non-integration process "
                                 f"{m.node_owner[ref]}"))
    return f


# ---------------------------------------------------------------- C4
def _ctype(mf) -> str:
    return _props(mf).get("ComponentType", "").upper()


def check_c4(m: Model, spec: Spec):
    f = []
    senders, receivers = m.sender_channels(), m.receiver_channels()
    timer = m.has_timer_start()
    if spec.ingress in ("IDOC", "HTTPS"):
        if not senders:
            f.append(Finding("C4", "ERROR", f"requested {spec.ingress} sender channel is absent"))
        for s in senders:
            if _ctype(s) != spec.ingress:
                f.append(Finding("C4", "ERROR", f"sender {s.get('id')} is {_ctype(s)}, requested {spec.ingress}"))
    elif spec.ingress == "TIMER":
        for s in senders:
            f.append(Finding("C4", "ERROR", f"unexpected {_ctype(s)} sender {s.get('id')} for TIMER ingress"))
        if not timer:
            f.append(Finding("C4", "ERROR", "requested timer start event is absent"))
    elif spec.ingress == "DUAL":
        if not senders:
            f.append(Finding("C4", "ERROR", "DUAL ingress requires a message sender channel"))
        if not timer:
            f.append(Finding("C4", "ERROR", "requested timer start event is absent"))
    if not receivers:
        f.append(Finding("C4", "ERROR", f"requested {spec.target} receiver channel is absent"))
    for r in receivers:
        if _ctype(r) != spec.target:
            f.append(Finding("C4", "ERROR", f"receiver {r.get('id')} is {_ctype(r)}, requested {spec.target}"))
    return f


# ---------------------------------------------------------------- C5
def _declared_params(prop_root) -> set:
    names = set()
    for param in prop_root.iter("param"):
        n = param.findtext("name") or param.findtext("key")
        if n:
            names.add(n.strip())
    return names


def check_c5(bundle: Bundle, prop_root):
    used = set(PLACEHOLDER.findall(bundle.iflw))
    declared = _declared_params(prop_root)
    f = [Finding("C5", "ERROR", f"parameter {{{{{p}}}}} is used but not declared") for p in sorted(used - declared)]
    f += [Finding("C5", "WARN", f"parameter {p} is declared but never used") for p in sorted(declared - used)]
    return f


# ---------------------------------------------------------------- C6
def check_c6(bundle: Bundle, root):
    f = []
    refs = set()
    for value in _all_property_values(root):
        base = value.replace("\\", "/").rsplit("/", 1)[-1]
        if base in bundle.resources:
            refs.add(base)
        elif base.lower().endswith(ARTIFACT_EXT):
            f.append(Finding("C6", "ERROR", f"referenced artifact {base} is not in the bundle"))
    for name in bundle.resources:
        if name.lower().endswith(ARTIFACT_EXT) and name not in refs:
            f.append(Finding("C6", "ERROR", f"shipped artifact {name} is never referenced"))
    return f


# ---------------------------------------------------------------- C7
def check_c7(root):
    if root.find(_q(BPMNDI, "BPMNDiagram")) is None:
        return [Finding("C7", "WARN", "no BPMN diagram-interchange section")]
    return []


# ---------------------------------------------------------------- API
def check_bundle(bundle: Bundle, spec: Spec) -> list:
    """Run C1-C7 and return all findings. A bundle passes when no finding is an ERROR."""
    if spec.ingress not in INGRESS or spec.target not in TARGETS:
        raise ValueError(f"unsupported specification {spec}")
    findings, root, prop_root = check_c1(bundle)
    if root is None or prop_root is None:
        return findings  # structural checks need parseable iflw and propdef
    m = Model(root)
    findings += check_c2(m)
    findings += check_c3(m)
    findings += check_c4(m, spec)
    findings += check_c5(bundle, prop_root)
    findings += check_c6(bundle, root)
    findings += check_c7(root)
    return findings


def passes(findings) -> bool:
    return not any(x.severity == "ERROR" for x in findings)


def normalized_hash(iflw: str, iflow_id: str, iflow_name: str) -> str:
    """Hash of the .iflw with the iFlow identifier and name replaced by placeholders."""
    text = iflw.replace(iflow_id, "<IFLOW_ID>").replace(iflow_name, "<IFLOW_NAME>")
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("bundle")
    ap.add_argument("--ingress", required=True, choices=sorted(INGRESS))
    ap.add_argument("--target", required=True, choices=sorted(TARGETS))
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)
    findings = check_bundle(load_bundle(a.bundle), Spec(a.ingress, a.target))
    if a.json:
        print(json.dumps({"pass": passes(findings), "findings": [asdict(x) for x in findings]}, indent=2))
    else:
        for x in findings:
            print(f"{x.severity:5} {x.check}  {x.message}")
        print("PASS" if passes(findings) else "FAIL")
    return 0 if passes(findings) else 1


if __name__ == "__main__":
    sys.exit(main())
