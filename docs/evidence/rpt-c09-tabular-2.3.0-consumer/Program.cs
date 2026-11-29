using Incursa.Tabular;
using Incursa.Tabular.Transforms;

const string transformJson = """
{"format":"incursa.tabular.transform/v1","id":"report-prepared-value","version":"1.0.0","catalogVersion":"incursa.tabular.functions/v1",
 "inputs":[{"port":"facts","schema":{"id":"facts","version":"1.0.0","columns":[{"name":"Quantity","type":"decimal","nullable":false},{"name":"Rate","type":"decimal","nullable":false}]}}],
 "destination":{"id":"prepared-report-data","version":"1.0.0","columns":[{"name":"Quantity","type":"decimal","nullable":false},{"name":"Rate","type":"decimal","nullable":false},{"name":"PreparedValue","type":"decimal","nullable":false}]},"parameters":[],"components":[],
 "operations":[
  {"id":"prepare-value","op":"derive","dependsOn":[],"arguments":{"target":"PreparedValue","type":"decimal","value":{"call":"multiply","args":[{"column":"Quantity"},{"column":"Rate"}]}}}
 ]}
""";

var definition = new TabularDefinition(
    new TabularSchema([
        new TabularColumn("Quantity", TabularScalarKind.Decimal, false),
        new TabularColumn("Rate", TabularScalarKind.Decimal, false),
    ]),
    "facts",
    TabularOrdering.Preserved);
var source = new TabularSnapshot(
    definition,
    [[TabularValue.FromDecimal(10m), TabularValue.FromDecimal(11m)]],
    "facts",
    "1",
    "RPT-C09 package-only qualification");

var compiled = new TransformCompiler().Compile(TransformDocumentCodec.Parse(transformJson));
var result = await TransformRunner.RunAsync(
    compiled,
    new Dictionary<string, ITabularSource> { ["facts"] = source });
var prepared = result.Accepted.Single()["PreparedValue"].GetBigDecimal().ToDecimalExact();

if (prepared != 110m || result.TotalRows != 1 || result.TotalRejectedRows != 0)
{
    throw new InvalidOperationException(
        $"Unexpected qualification result: prepared={prepared}, rows={result.TotalRows}, rejected={result.TotalRejectedRows}.");
}

var coreAssembly = typeof(TabularDefinition).Assembly.GetName();
var transformsAssembly = typeof(TransformCompiler).Assembly.GetName();
Console.WriteLine(
    $"PASS prepared={prepared} rows={result.TotalRows} rejected={result.TotalRejectedRows} " +
    $"coreAssembly={coreAssembly.Name}/{coreAssembly.Version} " +
    $"transformsAssembly={transformsAssembly.Name}/{transformsAssembly.Version}");
