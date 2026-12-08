import com.sap.gateway.ip.core.customdev.util.Message
def Message processData(Message message) {
    def ex = message.getProperties().get("CamelExceptionCaught")
    def log = messageLogFactory.getMessageLog(message)
    if (log != null && ex != null) {
        log.setStringProperty("Failure_RootCause", ex.getMessage() ?: "Unspecified error")
    }
    return message
}
