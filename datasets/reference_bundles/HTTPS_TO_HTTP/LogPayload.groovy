import com.sap.gateway.ip.core.customdev.util.Message
def Message processData(Message message) {
    def body = message.getBody(String)
    def log = messageLogFactory.getMessageLog(message)
    if (log != null && body) {
        log.addAttachmentAsString("Payload", body, "application/xml")
    }
    return message
}
