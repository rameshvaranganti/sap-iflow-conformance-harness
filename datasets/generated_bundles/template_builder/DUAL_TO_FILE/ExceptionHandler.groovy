package script
import com.sap.gateway.ip.core.customdev.util.Message
def Message processData(Message message) {
    def ex = message.getProperties().get("CamelExceptionCaught") as Exception
    def log = messageLogFactory.getMessageLog(message)
    if (log != null && ex != null) {
        StringWriter sw = new StringWriter()
        ex.printStackTrace(new PrintWriter(sw))
        log.addAttachmentAsString("Exception_StackTrace", sw.toString(), "text/plain")
        log.setStringProperty("Failure_RootCause", ex.getMessage() ?: "Unspecified error")
    }
    return message
}