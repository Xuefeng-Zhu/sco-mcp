Class Rush.WeatherCube Extends %DeepSee.CubeDefinition [ DependsOn = SC.Data.RushForecast ]
{
XData Cube [ XMLNamespace = "http://www.intersystems.com/deepsee" ]
{
<cube name="RushWeather" sourceClass="SC.Data.RushForecast">
 <dimension name="Warehouse"><hierarchy name="H1"><level name="Code" sourceProperty="warehouse"/></hierarchy></dimension>
 <dimension name="Alert"><hierarchy name="H1"><level name="Risk" sourceProperty="risk"/></hierarchy></dimension>
</cube>
}
}
