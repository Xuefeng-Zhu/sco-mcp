Class Rush.Forecast Extends %Persistent
{
Property Warehouse As %String;
Property ForecastDay As %String;
Property Humidity As %Integer;
Property Risk As %String;
Index ByDay On (Warehouse, ForecastDay) [ Unique ];
}
