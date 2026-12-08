"""Mutation operators for evaluating the harness (RQ3).

Targeted operators M1-M10 each aim at one check. Out-of-scope operators M11-M16 change
behaviour that no static check targets. Each operator takes a bundle as {file name: text}
plus its specification and returns a mutated copy, or None where it does not apply.
"""
from __future__ import annotations

import re

SWAP_SENDER = {"HTTPS": "IDOC", "IDOC": "HTTPS"}
NEXT_TARGET = {"SFTP": "HTTP", "HTTP": "File", "File": "ProcessDirect", "ProcessDirect": "SFTP"}


def _sub_once(pattern, repl, text, flags=0):
    new, n = re.subn(pattern, repl, text, count=1, flags=flags)
    if n != 1:
        raise ValueError(f"mutation pattern not found: {pattern}")
    return new


def _with(files, **changes):
    out = dict(files)
    for k, v in changes.items():
        k = k.replace("__", ".")
        if v is None:
            out.pop(k, None)
        else:
            out[k] = v
    return out


# ---------------------------------------------------------------- targeted (M1-M10)
def m1_dangling_process_ref(files, spec):
    return _with(files, scenario__iflw=_sub_once(r'processRef="Process_1"', 'processRef="Process_Missing"',
                                                 files["scenario.iflw"]))


def m2_dangling_sequence_flow(files, spec):
    return _with(files, scenario__iflw=_sub_once(r'(<bpmn2:sequenceFlow id="Process_1_F1" sourceRef="[^"]+" targetRef=")[^"]+"',
                                                 r'\1Missing_Node"', files["scenario.iflw"]))


def m3_wrong_receiver_adapter(files, spec):
    iflw = files["scenario.iflw"]
    m = re.search(r'(<bpmn2:messageFlow id="Channel_Receiver".*?key="ComponentType" value=")([^"]+)"', iflw, re.S)
    return _with(files, scenario__iflw=iflw[:m.start(2)] + NEXT_TARGET[m.group(2)] + iflw[m.end(2):])


def m4_wrong_sender_adapter(files, spec):
    if spec.ingress == "TIMER":
        return None
    iflw = files["scenario.iflw"]
    m = re.search(r'(<bpmn2:messageFlow id="Channel_Sender".*?key="ComponentType" value=")([^"]+)"', iflw, re.S)
    return _with(files, scenario__iflw=iflw[:m.start(2)] + SWAP_SENDER[m.group(2)] + iflw[m.end(2):])


def m5_timer_start_removed(files, spec):
    if spec.ingress not in ("TIMER", "DUAL"):
        return None
    pid = "Process_1" if spec.ingress == "TIMER" else "Process_2"
    return _with(files, scenario__iflw=_sub_once(
        rf'\s*<bpmn2:timerEventDefinition id="{pid}_TimerDef">.*?</bpmn2:timerEventDefinition>', "",
        files["scenario.iflw"], re.S))


def m6_undeclared_parameter(files, spec):
    return _with(files, parameters__propdef=_sub_once(r"\s*<param><name>RECEIVER_ADDRESS</name>.*?</param>", "",
                                                      files["parameters.propdef"], re.S))


def m7_orphan_artifact(files, spec):
    out = dict(files)
    out["Unused.groovy"] = "def Message processData(message) { return message }\n"
    return out


def m8_missing_artifact(files, spec):
    out = dict(files)
    del out["LogPayload.groovy"]
    return out


def m9_channel_in_local_process(files, spec):
    """Add a local process and attach the receiver channel to its end event."""
    local = """  <bpmn2:process id="Process_Local" name="Local Process" isExecutable="false">
    <bpmn2:extensionElements>
      <ifl:property key="processType" value="directSubProcess"/>
    </bpmn2:extensionElements>
    <bpmn2:startEvent id="Local_Start" name="Start">
      <bpmn2:outgoing>Local_F1</bpmn2:outgoing>
    </bpmn2:startEvent>
    <bpmn2:endEvent id="Local_End" name="End">
      <bpmn2:incoming>Local_F1</bpmn2:incoming>
      <bpmn2:messageEventDefinition id="Local_EndDef"/>
    </bpmn2:endEvent>
    <bpmn2:sequenceFlow id="Local_F1" sourceRef="Local_Start" targetRef="Local_End"/>
  </bpmn2:process>
"""
    iflw = _sub_once(r'(<bpmn2:messageFlow id="Channel_Receiver" sourceRef=")[^"]+"', r'\1Local_End"',
                     files["scenario.iflw"])
    iflw = _sub_once(r"(  <bpmndi:BPMNDiagram)", local.replace("\\", "\\\\") + r"\1", iflw)
    return _with(files, scenario__iflw=iflw)


def m10_truncated_xml(files, spec):
    iflw = files["scenario.iflw"]
    return _with(files, scenario__iflw=iflw[: len(iflw) // 2])


# ---------------------------------------------------------------- out of scope (M11-M16)
def m11_wrong_mapping_logic(files, spec):
    return _with(files, Mapping__xsl=_sub_once(r'select="//OrderId"', 'select="//CustomerId"', files["Mapping.xsl"]))


def m12_wrong_receiver_address(files, spec):
    return _with(files, parameters__propdef=_sub_once(r"<value>/target/orders</value>",
                                                      "<value>/target/invoices</value>",
                                                      files["parameters.propdef"]))


def m13_wrong_authentication(files, spec):
    return _with(files, scenario__iflw=_sub_once(r'key="authenticationMethod" value="Basic"',
                                                 'key="authenticationMethod" value="ClientCertificate"',
                                                 files["scenario.iflw"]))


def m14_wrong_routing_condition(files, spec):
    """Applies only to router variants (reference_generator with_router=True)."""
    if "conditionExpression" not in files["scenario.iflw"]:
        return None
    return _with(files, scenario__iflw=_sub_once(r"\} = 'A'", "} = 'B'", files["scenario.iflw"]))


def m15_wrong_timer_schedule(files, spec):
    if spec.ingress not in ("TIMER", "DUAL"):
        return None
    return _with(files, parameters__propdef=_sub_once(r"<value>0 0 2 \* \* \?</value>",
                                                      "<value>0 0 14 * * ?</value>",
                                                      files["parameters.propdef"]))


def m16_wrong_script_logic(files, spec):
    return _with(files, LogPayload__groovy=_sub_once(r"if \(log != null && body\)", "if (log != null && !body)",
                                                     files["LogPayload.groovy"]))


TARGETED = [
    ("M1", "dangling processRef", m1_dangling_process_ref, "C2"),
    ("M2", "dangling sequence flow", m2_dangling_sequence_flow, "C2"),
    ("M3", "wrong receiver adapter", m3_wrong_receiver_adapter, "C4"),
    ("M4", "wrong sender adapter", m4_wrong_sender_adapter, "C4"),
    ("M5", "timer start removed", m5_timer_start_removed, "C4"),
    ("M6", "undeclared parameter", m6_undeclared_parameter, "C5"),
    ("M7", "orphan artifact", m7_orphan_artifact, "C6"),
    ("M8", "missing artifact", m8_missing_artifact, "C6"),
    ("M9", "channel in local process", m9_channel_in_local_process, "C3"),
    ("M10", "truncated XML", m10_truncated_xml, "C1"),
]

OUT_OF_SCOPE = [
    ("M11", "wrong mapping logic", m11_wrong_mapping_logic, None),
    ("M12", "wrong receiver address", m12_wrong_receiver_address, None),
    ("M13", "wrong authentication type", m13_wrong_authentication, None),
    ("M14", "wrong routing condition", m14_wrong_routing_condition, None),
    ("M15", "wrong timer schedule", m15_wrong_timer_schedule, None),
    ("M16", "wrong Groovy script logic", m16_wrong_script_logic, None),
]
