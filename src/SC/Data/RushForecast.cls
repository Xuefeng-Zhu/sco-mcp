/// Current seven-day forecast. The external key is the warehouse and ISO date.
Class SC.Data.RushForecast Extends SC.Core.Data.CustomObjectBase
{
Property warehouse As %String(MAXLEN = 64) [ Required ];
Property forecastDay As %String(MAXLEN = 10) [ Required ];
Property humidity As %Integer(MAXVAL = 100, MINVAL = 0) [ Required ];
Property risk As %String(VALUELIST = ",High,Normal") [ Required ];

Index ByDay On (warehouse, forecastDay) [ Unique ];
}
