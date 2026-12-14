using NotificationHub.Application.Interfaces;
using NotificationHub.EmailWorker;
using NotificationHub.EmailWorker.Configuration;
using NotificationHub.EmailWorker.Messaging;
using NotificationHub.Infrastructure.Configuration;
using NotificationHub.Infrastructure.Messaging;
using NotificationHub.Infrastructure.Redis;
using StackExchange.Redis;

var builder = Host.CreateApplicationBuilder(args);
//builder.Services.AddHostedService<Worker>();



var kafkaSettings = builder.Configuration
    .GetSection("Kafka")
    .Get<KafkaSettings>()!;

var redisConnection =
    builder.Configuration["Redis:ConnectionString"]!;

var redis =
    ConnectionMultiplexer.Connect(redisConnection);
builder.Services.AddSingleton(kafkaSettings);

builder.Services.AddSingleton<IKafkaProducer, KafkaProducer>();

builder.Services.AddSingleton<IConnectionMultiplexer>(
    redis);

builder.Services.AddSingleton<IIdempotencyService,
    RedisIdempotencyService>();

builder.Services.AddSingleton<KafkaConsumer>();


using var cancellationTokenSource = new CancellationTokenSource();

Console.CancelKeyPress += (_, e) =>
{
    e.Cancel = true;
    cancellationTokenSource.Cancel();
};
builder.Services.AddHostedService<KafkaConsumer>();
//await consumer.StartAsync(
//    cancellationTokenSource.Token);
var host = builder.Build();
host.Run();
