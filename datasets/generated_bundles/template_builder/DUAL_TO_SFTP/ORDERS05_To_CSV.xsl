<?xml version="1.0" encoding="UTF-8"?>
<xsl:stylesheet version="3.0" xmlns:xsl="http://www.w3.org/1999/XSL/Transform">
  <xsl:output method="text" encoding="UTF-8"/>
  <xsl:template match="/">
    <xsl:text>IDOC_NUM,PO_NUM,LINE_ITEM,MATERIAL,QTY&#10;</xsl:text>
    <xsl:for-each select="//*:E1EDP01">
      <xsl:value-of select="string(//*:EDI_DC40/*:DOCNUM)"/><xsl:text>,</xsl:text>
      <xsl:value-of select="string(//*:E1EDK02[*:QUALF='001']/*:BELNR)"/><xsl:text>,</xsl:text>
      <xsl:value-of select="string(*:POSEX)"/><xsl:text>,</xsl:text>
      <xsl:value-of select="string(*:E1EDP19/*:IDTNR)"/><xsl:text>,</xsl:text>
      <xsl:value-of select="string(*:MENGE)"/><xsl:text>&#10;</xsl:text>
    </xsl:for-each>
  </xsl:template>
</xsl:stylesheet>