using NotificationHub.Infrastructure.Configuration;
using NotificationHub.Infrastructure.Messaging;
using NotificationHub.RetryWorker;
using NotificationHub.RetryWorker.Messaging;

var builder = Host.CreateApplicationBuilder(args);
//builder.Services.AddHostedService<Worker>();
var configuration = new ConfigurationBuilder()
    .AddJsonFile("appsettings.json")
    .Build();

var kafkaSettings = configuration
    .GetSection("Kafka")
    .Get<KafkaSettings>()!;
var kafkaProducer = new KafkaProducer(kafkaSettings);
var consumer = new KafkaRetryConsumer(kafkaSettings,kafkaProducer);

await consumer.StartAsync(
    CancellationToken.None);
var host = builder.Build();
host.Run();
