/// Native DTL. Exactly the threshold is normal.
Class Rush.MapForecast Extends Ens.DataTransformDTL [ DependsOn = (Rush.Reading, SC.Data.RushForecast) ]
{
Parameter IGNOREMISSINGSOURCE = 0;
Parameter REPORTERRORS = 1;

XData DTL [ XMLNamespace = "http://www.intersystems.com/dtl" ]
{
<transform sourceClass="Rush.Reading" targetClass="SC.Data.RushForecast" create="new" language="objectscript">
  <assign property="target.uid" value='source.Location_"/"_source.Day' action="set"/>
  <assign property="target.warehouse" value="source.Location" action="set"/>
  <assign property="target.forecastDay" value="source.Day" action="set"/>
  <assign property="target.humidity" value="source.Humidity" action="set"/>
  <assign property="target.risk" value='$select(source.Humidity&gt;source.Threshold:"High",1:"Normal")' action="set"/>
</transform>
}
}
