/// The complete validated snapshot travels in one traceable production message.
Class Rush.ForecastBatch Extends Ens.Request
{
Property Fetched As %String;
Property Readings As list Of Rush.Reading;
}
