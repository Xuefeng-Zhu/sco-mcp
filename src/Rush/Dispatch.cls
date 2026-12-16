/// IRIS imports this folder item when IPM compiles the Rush package in SC.
Class Rush.Dispatch Extends %DeepSee.UserLibrary.Container [ DependsOn = (Rush.ShiftKPI, Rush.SupplierKPI) ]
{
XData Contents [ XMLNamespace = "http://www.intersystems.com/deepsee/library" ]
{
<items>
  <dashboard xmlns="http://www.intersystems.com/deepsee/library" name="Dispatch" folderName="Rush" title="Warehouse dispatch" shared="true" public="false" gridRows="10" gridCols="10" snapGrid="true" snapTo="true" showTitleBar="true">
    <widget name="Shift" type="pivot" subtype="pivot" title="Warehouse checks" dataSource="Rush/Shift.kpi" homeRowL="0" homeColL="0" colSpanL="10" rowSpanL="5" showToolbar="true">
      <dataProperty label="Current" dataValue="Value" display="value" showAs="value"/>
      <dataProperty label="Detail" dataValue="Context" display="value" showAs="value"/>
      <dataProperty label="Period" dataValue="Window" display="value" showAs="value"/>
      <dataProperty label="Next step" dataValue="Action" display="value" showAs="value"/>
    </widget>
    <widget name="Suppliers" type="pivot" subtype="pivot" title="Supplier performance · lowest on-time rate first" dataSource="Rush/Suppliers.kpi" homeRowL="5" homeColL="0" colSpanL="10" rowSpanL="5" showToolbar="true">
      <dataProperty label="Received" dataValue="Received" display="value" showAs="value"/>
      <dataProperty label="On time" dataValue="OnTime" display="value" showAs="value"/>
      <dataProperty label="Late" dataValue="Late" display="value" showAs="value"/>
      <dataProperty label="On-time rate" dataValue="Rate" display="value" showAs="value"/>
    </widget>
  </dashboard>
</items>
}
}
