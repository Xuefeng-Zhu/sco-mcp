Class Rush.WeatherCube Extends %DeepSee.CubeDefinition [ DependsOn = Rush.Forecast ]
{
XData Cube [ XMLNamespace = "http://www.intersystems.com/deepsee" ]
{
<cube name="RushWeather" sourceClass="Rush.Forecast">
 <dimension name="Warehouse"><hierarchy name="H1"><level name="Code" sourceProperty="Warehouse"/></hierarchy></dimension>
 <dimension name="Alert"><hierarchy name="H1"><level name="Risk" sourceProperty="Risk"/></hierarchy></dimension>
</cube>
}
}
