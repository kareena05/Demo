using NotificationHub.SmsWorker;
using NotificationHub.SmsWorker.Configuration;
using NotificationHub.SmsWorker.Messaging;

var builder = Host.CreateApplicationBuilder(args);
//builder.Services.AddHostedService<Worker>();

var configuration = new ConfigurationBuilder()
    .AddJsonFile("appsettings.json")
    .Build();

var kafkaSettings = configuration
    .GetSection("Kafka")
    .Get<KafkaSettings>()!;

var consumer = new KafkaConsumer(kafkaSettings);

using var cancellationTokenSource = new CancellationTokenSource();

Console.CancelKeyPress += (_, e) =>
{
    e.Cancel = true;
    cancellationTokenSource.Cancel();
};

await consumer.StartAsync(
    cancellationTokenSource.Token);
var host = builder.Build();
host.Run();
