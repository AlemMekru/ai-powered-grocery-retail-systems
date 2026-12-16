var builder = WebApplication.CreateBuilder(args);

builder.Services.AddHealthChecks();

var app = builder.Build();

app.MapGet("/", () => Results.Ok(new
{
    application = "AI-Powered Mission-Critical Grocery Retail Systems",
    service = "GroceryRetail.Api",
    version = "1.0.0"
}));

app.MapHealthChecks("/api/health");

app.Run();