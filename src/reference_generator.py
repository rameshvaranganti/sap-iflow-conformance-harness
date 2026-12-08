"""Reference generator: emits a correct bundle for each specification (RQ2 positive control).

Each bundle has external sender/receiver participants without process references, channels
attached to the integration process, a timer start event where requested, a mapping step, a
logging step, an exception sub-process that calls the error-handling script, declared
parameters and a diagram section. DUAL = one HTTPS-triggered process plus one timer process.

    python src/reference_generator.py datasets/specifications/specs.json datasets/reference_bundles
"""
from __future__ import annotations

import json
import pathlib
import sys

ADAPTER = {"SFTP": "SFTP", "HTTP": "HTTP", "FILE": "File", "PROCESSDIRECT": "ProcessDirect"}

HEADER = """<?xml version="1.0" encoding="UTF-8"?>
<bpmn2:definitions xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance"
                   xmlns:bpmn2="http://www.omg.org/spec/BPMN/20100524/MODEL"
                   xmlns:bpmndi="http://www.omg.org/spec/BPMN/20100524/DI"
                   xmlns:ifl="http://sap.com/xi/content/iflow"
                   id="Definitions_{iid}" targetNamespace="http://sap.com/xi/content/iflow">
"""

MAPPING_XSL = """<?xml version="1.0" encoding="UTF-8"?>
<xsl:stylesheet version="3.0" xmlns:xsl="http://www.w3.org/1999/XSL/Transform">
  <xsl:output method="xml" indent="yes"/>
  <xsl:template match="/">
    <Order>
      <OrderId><xsl:value-of select="//OrderId"/></OrderId>
      <Quantity><xsl:value-of select="//Quantity"/></Quantity>
    </Order>
  </xsl:template>
</xsl:stylesheet>
"""

LOG_GROOVY = """import com.sap.gateway.ip.core.customdev.util.Message
def Message processData(Message message) {
    def body = message.getBody(String)
    def log = messageLogFactory.getMessageLog(message)
    if (log != null && body) {
        log.addAttachmentAsString("Payload", body, "application/xml")
    }
    return message
}
"""

EXC_GROOVY = """import com.sap.gateway.ip.core.customdev.util.Message
def Message processData(Message message) {
    def ex = message.getProperties().get("CamelExceptionCaught")
    def log = messageLogFactory.getMessageLog(message)
    if (log != null && ex != null) {
        log.setStringProperty("Failure_RootCause", ex.getMessage() ?: "Unspecified error")
    }
    return message
}
"""


def _main_process(pid, start_xml, with_router):
    """Integration process: start -> mapping -> [router ->] log -> message end, plus exception sub-process."""
    if with_router:
        route = f"""
    <bpmn2:exclusiveGateway id="{pid}_Router" name="Route by type" default="{pid}_F_Default">
      <bpmn2:incoming>{pid}_F2</bpmn2:incoming>
      <bpmn2:outgoing>{pid}_F_TypeA</bpmn2:outgoing>
      <bpmn2:outgoing>{pid}_F_Default</bpmn2:outgoing>
    </bpmn2:exclusiveGateway>
    <bpmn2:sequenceFlow id="{pid}_F2" sourceRef="{pid}_Map" targetRef="{pid}_Router"/>
    <bpmn2:sequenceFlow id="{pid}_F_TypeA" sourceRef="{pid}_Router" targetRef="{pid}_Log">
      <bpmn2:conditionExpression xsi:type="bpmn2:tFormalExpression">${{header.OrderType}} = 'A'</bpmn2:conditionExpression>
    </bpmn2:sequenceFlow>
    <bpmn2:sequenceFlow id="{pid}_F_Default" sourceRef="{pid}_Router" targetRef="{pid}_End"/>"""
        map_out, log_in, end_in = f"{pid}_F2", f"{pid}_F_TypeA", (f"{pid}_F3", f"{pid}_F_Default")
    else:
        route = f"""
    <bpmn2:sequenceFlow id="{pid}_F2" sourceRef="{pid}_Map" targetRef="{pid}_Log"/>"""
        map_out, log_in, end_in = f"{pid}_F2", f"{pid}_F2", (f"{pid}_F3",)
    end_incoming = "".join(f"\n      <bpmn2:incoming>{x}</bpmn2:incoming>" for x in end_in)
    return f"""  <bpmn2:process id="{pid}" name="Integration Process {pid}" isExecutable="true">
{start_xml}
    <bpmn2:callActivity id="{pid}_Map" name="Map Order">
      <bpmn2:extensionElements>
        <ifl:property key="activityType" value="Mapping"/>
        <ifl:property key="mappinguri" value="Mapping.xsl"/>
      </bpmn2:extensionElements>
      <bpmn2:incoming>{pid}_F1</bpmn2:incoming>
      <bpmn2:outgoing>{map_out}</bpmn2:outgoing>
    </bpmn2:callActivity>
    <bpmn2:callActivity id="{pid}_Log" name="Log Payload">
      <bpmn2:extensionElements>
        <ifl:property key="activityType" value="Script"/>
        <ifl:property key="script" value="LogPayload.groovy"/>
      </bpmn2:extensionElements>
      <bpmn2:incoming>{log_in}</bpmn2:incoming>
      <bpmn2:outgoing>{pid}_F3</bpmn2:outgoing>
    </bpmn2:callActivity>
    <bpmn2:endEvent id="{pid}_End" name="Send">{end_incoming}
      <bpmn2:messageEventDefinition id="{pid}_EndDef"/>
    </bpmn2:endEvent>
    <bpmn2:sequenceFlow id="{pid}_F1" sourceRef="{pid}_Start" targetRef="{pid}_Map"/>{route}
    <bpmn2:sequenceFlow id="{pid}_F3" sourceRef="{pid}_Log" targetRef="{pid}_End"/>
    <bpmn2:subProcess id="{pid}_Exc" name="Exception Subprocess" triggeredByEvent="true">
      <bpmn2:startEvent id="{pid}_ExcStart" name="Error Start">
        <bpmn2:outgoing>{pid}_EF1</bpmn2:outgoing>
        <bpmn2:errorEventDefinition id="{pid}_ExcDef"/>
      </bpmn2:startEvent>
      <bpmn2:callActivity id="{pid}_ExcScript" name="Handle Error">
        <bpmn2:extensionElements>
          <ifl:property key="activityType" value="Script"/>
          <ifl:property key="script" value="ExceptionHandler.groovy"/>
        </bpmn2:extensionElements>
        <bpmn2:incoming>{pid}_EF1</bpmn2:incoming>
        <bpmn2:outgoing>{pid}_EF2</bpmn2:outgoing>
      </bpmn2:callActivity>
      <bpmn2:endEvent id="{pid}_ExcEnd" name="Error End">
        <bpmn2:incoming>{pid}_EF2</bpmn2:incoming>
      </bpmn2:endEvent>
      <bpmn2:sequenceFlow id="{pid}_EF1" sourceRef="{pid}_ExcStart" targetRef="{pid}_ExcScript"/>
      <bpmn2:sequenceFlow id="{pid}_EF2" sourceRef="{pid}_ExcScript" targetRef="{pid}_ExcEnd"/>
    </bpmn2:subProcess>
  </bpmn2:process>
"""


def _timer_start(pid):
    return f"""    <bpmn2:startEvent id="{pid}_Start" name="Timer Start">
      <bpmn2:outgoing>{pid}_F1</bpmn2:outgoing>
      <bpmn2:timerEventDefinition id="{pid}_TimerDef">
        <bpmn2:extensionElements>
          <ifl:property key="scheduleKey" value="{{{{TIMER_SCHEDULE}}}}"/>
        </bpmn2:extensionElements>
      </bpmn2:timerEventDefinition>
    </bpmn2:startEvent>"""


def _message_start(pid):
    return f"""    <bpmn2:startEvent id="{pid}_Start" name="Message Start">
      <bpmn2:outgoing>{pid}_F1</bpmn2:outgoing>
      <bpmn2:messageEventDefinition id="{pid}_StartDef"/>
    </bpmn2:startEvent>"""


def build_reference_bundle(ingress: str, target: str, with_router: bool = False) -> dict:
    """Return {file name: text} for a correct bundle of the given specification."""
    iid = f"REF_{ingress}_TO_{target}"
    params = {"RECEIVER_ADDRESS": "/target/orders", "RECEIVER_CREDENTIAL": "RECEIVER_CRED"}
    sender_part, extra_parts = [], []
    flows, processes = [], []

    if ingress in ("IDOC", "HTTPS", "DUAL"):
        sender_type = "HTTPS" if ingress == "DUAL" else ingress
        sender_part = ['    <bpmn2:participant id="Sender" name="Sender" ifl:type="EndpointSender"/>']
        flows.append(f"""    <bpmn2:messageFlow id="Channel_Sender" sourceRef="Sender" targetRef="Process_1_Start">
      <bpmn2:extensionElements>
        <ifl:property key="ComponentType" value="{sender_type}"/>
        <ifl:property key="address" value="{{{{SENDER_ADDRESS}}}}"/>
      </bpmn2:extensionElements>
    </bpmn2:messageFlow>""")
        params["SENDER_ADDRESS"] = "/orders/inbound"
        processes.append(_main_process("Process_1", _message_start("Process_1"), with_router))
    else:  # TIMER
        processes.append(_main_process("Process_1", _timer_start("Process_1"), with_router))
    if ingress in ("TIMER", "DUAL"):
        params["TIMER_SCHEDULE"] = "0 0 2 * * ?"
    if ingress == "DUAL":
        processes.append(f"""  <bpmn2:process id="Process_2" name="Integration Process Process_2" isExecutable="true">
{_timer_start("Process_2")}
    <bpmn2:callActivity id="Process_2_Log" name="Log Run">
      <bpmn2:extensionElements>
        <ifl:property key="activityType" value="Script"/>
        <ifl:property key="script" value="LogPayload.groovy"/>
      </bpmn2:extensionElements>
      <bpmn2:incoming>Process_2_F1</bpmn2:incoming>
      <bpmn2:outgoing>Process_2_F2</bpmn2:outgoing>
    </bpmn2:callActivity>
    <bpmn2:endEvent id="Process_2_End" name="End">
      <bpmn2:incoming>Process_2_F2</bpmn2:incoming>
    </bpmn2:endEvent>
    <bpmn2:sequenceFlow id="Process_2_F1" sourceRef="Process_2_Start" targetRef="Process_2_Log"/>
    <bpmn2:sequenceFlow id="Process_2_F2" sourceRef="Process_2_Log" targetRef="Process_2_End"/>
  </bpmn2:process>
""")
        extra_parts = ['    <bpmn2:participant id="Participant_2" name="Integration Process 2" '
                       'ifl:type="IntegrationProcess" processRef="Process_2"/>']
    participants = (sender_part
                    + ['    <bpmn2:participant id="Participant_1" name="Integration Process 1" '
                       'ifl:type="IntegrationProcess" processRef="Process_1"/>']
                    + extra_parts
                    + ['    <bpmn2:participant id="Receiver" name="Receiver" ifl:type="EndpointRecevier"/>'])
    flows.append(f"""    <bpmn2:messageFlow id="Channel_Receiver" sourceRef="Process_1_End" targetRef="Receiver">
      <bpmn2:extensionElements>
        <ifl:property key="ComponentType" value="{ADAPTER[target]}"/>
        <ifl:property key="address" value="{{{{RECEIVER_ADDRESS}}}}"/>
        <ifl:property key="authenticationMethod" value="Basic"/>
        <ifl:property key="credentialName" value="{{{{RECEIVER_CREDENTIAL}}}}"/>
      </bpmn2:extensionElements>
    </bpmn2:messageFlow>""")

    iflw = (HEADER.format(iid=iid)
            + f'  <bpmn2:collaboration id="Collaboration_1" name="{iid}">\n'
            + "\n".join(participants) + "\n" + "\n".join(flows) + "\n  </bpmn2:collaboration>\n"
            + "".join(processes)
            + '  <bpmndi:BPMNDiagram id="BPMNDiagram_1" name="Default Collaboration Diagram">\n'
            + '    <bpmndi:BPMNPlane id="BPMNPlane_1" bpmnElement="Collaboration_1"/>\n'
            + "  </bpmndi:BPMNDiagram>\n</bpmn2:definitions>\n")
    propdef = ('<?xml version="1.0" encoding="UTF-8"?>\n<parameters>\n'
               + "".join(f"  <param><name>{k}</name><type>xsd:string</type><value>{v}</value></param>\n"
                         for k, v in params.items())
               + "</parameters>\n")
    return {"scenario.iflw": iflw, "parameters.propdef": propdef, "Mapping.xsl": MAPPING_XSL,
            "LogPayload.groovy": LOG_GROOVY, "ExceptionHandler.groovy": EXC_GROOVY}


def write_bundle(files: dict, folder) -> None:
    folder = pathlib.Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    for name, text in files.items():
        (folder / name).write_text(text, encoding="utf-8", newline="\n")


def main(argv=None) -> int:
    argv = argv or sys.argv[1:]
    specs = json.loads(pathlib.Path(argv[0]).read_text())
    out = pathlib.Path(argv[1])
    for s in specs:
        write_bundle(build_reference_bundle(s["ingress"], s["target"]), out / s["id"])
    print(f"wrote {len(specs)} reference bundles to {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
