using System.Diagnostics;

var builder = WebApplication.CreateBuilder(args);

builder.Services.AddHealthChecks();

var app = builder.Build();

var projectRoot = Path.GetFullPath(
    Path.Combine(app.Environment.ContentRootPath, "..", "..")
);

var validationLock = new SemaphoreSlim(1, 1);

// Application information
app.MapGet("/", () => Results.Ok(new
{
    application = "AI-Powered Mission-Critical Grocery Retail Systems",
    service = "GroceryRetail.Api",
    version = "1.0.0"
}));

// Application health monitoring
app.MapHealthChecks("/api/health");

// Pricing validation endpoint
app.MapPost("/api/pricing/validate", async (
    string scenario,
    ILogger<Program> logger) =>
{
    var inputFile = scenario.ToLowerInvariant() switch
    {
        "valid" => "data/input/pricing_valid.csv",
        "incident" => "data/input/pricing_incident_001.csv",
        "recovered" => "data/output/pricing_recovered.csv",
        _ => null
    };

    if (inputFile is null)
    {
        return Results.BadRequest(new
        {
            message = "Invalid scenario.",
            allowed = new[] { "valid", "incident", "recovered" }
        });
    }

    var scriptPath = Path.Combine(
        projectRoot, "etl", "validate_pricing.py"
    );

    var filePath = Path.Combine(projectRoot, inputFile);

    if (!File.Exists(scriptPath) || !File.Exists(filePath))
    {
        return Results.Problem(
            "Validation script or pricing dataset is missing."
        );
    }

    if (!await validationLock.WaitAsync(0))
    {
        return Results.Conflict(new
        {
            message = "Another validation is already running."
        });
    }

    var executionId = Guid.NewGuid();
    var stopwatch = Stopwatch.StartNew();

    try
    {
        logger.LogInformation(
            "Starting validation {ExecutionId} for {Scenario}",
            executionId,
            scenario
        );

        var startInfo = new ProcessStartInfo
        {
            FileName = "python3",
            WorkingDirectory = projectRoot,
            RedirectStandardOutput = true,
            RedirectStandardError = true,
            UseShellExecute = false,
            CreateNoWindow = true
        };

        startInfo.ArgumentList.Add(scriptPath);
        startInfo.ArgumentList.Add(filePath);

        using var process = new Process
        {
            StartInfo = startInfo
        };

        process.Start();

        var stdout = process.StandardOutput.ReadToEndAsync();
        var stderr = process.StandardError.ReadToEndAsync();

        using var timeout = new CancellationTokenSource(
            TimeSpan.FromSeconds(60)
        );

        try
        {
            await process.WaitForExitAsync(timeout.Token);
        }
        catch (OperationCanceledException)
        {
            if (!process.HasExited)
                process.Kill(entireProcessTree: true);

            await process.WaitForExitAsync();

            return Results.Problem(
                "Pricing validation timed out.",
                statusCode: 504
            );
        }

        var output = await stdout;
        var errors = await stderr;

        stopwatch.Stop();

        var exitCode = process.ExitCode;

        var status = exitCode switch
        {
            0 => "SUCCESS",
            1 => "VALIDATION_FAILED",
            _ => "TECHNICAL_ERROR"
        };

        logger.LogInformation(
            "Validation {ExecutionId} completed with {Status}",
            executionId,
            status
        );

        var response = new
        {
            executionId,
            scenario,
            status,
            exitCode,
            durationMs = stopwatch.ElapsedMilliseconds,
            timestamp = DateTimeOffset.UtcNow,
            logs = (output + errors).Trim()
        };

        return Results.Json(
            response,
            statusCode: exitCode switch
            {
                0 => 200,
                1 => 422,
                _ => 500
            }
        );
    }
    catch (Exception ex)
    {
        logger.LogError(
            ex,
            "Validation execution failed: {ExecutionId}",
            executionId
        );

        return Results.Problem(
            "An unexpected validation error occurred.",
            statusCode: 500
        );
    }
    finally
    {
        validationLock.Release();
    }
});

app.Run();