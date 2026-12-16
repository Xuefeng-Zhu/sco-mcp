Class Rush.DeliveryCube Extends %DeepSee.CubeDefinition [ DependsOn = SC.Data.SupplyShipment]
{
XData Cube [ XMLNamespace = "http://www.intersystems.com/deepsee"]
{
<cube name="RushDelivery" sourceClass="SC.Data.SupplyShipment">
 <dimension name="Supplier"><hierarchy name="H1"><level name="Code" sourceProperty="supplierId"/></hierarchy></dimension>
 <dimension name="Receipt"><hierarchy name="H1"><level name="Eligible" sourceExpression="##class(Rush.Analytics).Eligible(%source.uid,%source.supplierId,%source.deliveredDateTime,%source.committedTimeOfArrival)"/></hierarchy></dimension>
 <dimension name="Timing"><hierarchy name="H1"><level name="Result" sourceExpression="$select(%source.deliveredDateTime]%source.committedTimeOfArrival:&quot;Late&quot;,1:&quot;OnTime&quot;)"/></hierarchy></dimension>
</cube>
}
}
