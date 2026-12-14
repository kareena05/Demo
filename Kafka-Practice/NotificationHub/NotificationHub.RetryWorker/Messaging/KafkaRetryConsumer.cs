using Confluent.Kafka;
using NotificationHub.Application.Constants;
using NotificationHub.Application.Events;
using NotificationHub.Application.Interfaces;
using NotificationHub.Infrastructure.Configuration;
using System;
using System.Collections.Generic;
using System.Linq;
using System.Text;
using System.Text.Json;
using System.Threading.Tasks;

namespace NotificationHub.RetryWorker.Messaging
{
    public class KafkaRetryConsumer
    {
        private readonly KafkaSettings _settings;
        private readonly IKafkaProducer _kafkaProducer;

        public KafkaRetryConsumer(KafkaSettings settings, IKafkaProducer kafkaProducer)
        {
            _settings = settings;
            _kafkaProducer = kafkaProducer;
        }

        public async Task StartAsync(CancellationToken cancellationToken)
        {
            var config = new ConsumerConfig
            {
                BootstrapServers = _settings.BootstrapServers,
                GroupId = _settings.GroupId,
                AutoOffsetReset = AutoOffsetReset.Earliest,
                EnableAutoCommit = false
            };

            using var consumer =
                new ConsumerBuilder<Ignore, string>(config).Build();

            consumer.Subscribe(KafkaTopics.NotificationRetry);

            Console.WriteLine("Retry Worker started.");
            Console.WriteLine("Waiting for retry messages...");

            try
            {
                while (!cancellationToken.IsCancellationRequested)
                {
                    var result = consumer.Consume(cancellationToken);
                    try
                    {
                        var retryEvent =
                        JsonSerializer.Deserialize<NotificationRetryEvent>(
                            result.Message.Value);

                        Console.WriteLine();
                        Console.WriteLine("Retry message received!");
                        Console.WriteLine(
                            $"NotificationId: {retryEvent?.Notification.NotificationId}");
                        Console.WriteLine(
                            $"RetryCount: {retryEvent?.RetryCount}");
                        // Simulate failure
                        throw new Exception("Simulated retry failure");
                        // For now, simulate successful processing.
                        Console.WriteLine("Retry processing successful.");

                        consumer.Commit(result);
                    }
                    catch (Exception ex)
                    {
                        NotificationRetryEvent retryEvent = null;
                        try
                        {

                         retryEvent =
       JsonSerializer.Deserialize<NotificationRetryEvent>(
           result.Message.Value);
                        }
                        catch (JsonException jsonexp)
                        {
                            Console.WriteLine($"Invalid JSON message: {jsonexp.Message}");

                            // For learning: don't retry malformed messages forever.
                            consumer.Commit(result);

                            continue;
                        }

                        if (retryEvent == null)
                        {
                            Console.WriteLine("Invalid retry message.");
                            consumer.Commit(result);
                            continue;
                        }

                        retryEvent.RetryCount++;

                        retryEvent.Error = ex.Message;
                        retryEvent.FailedAt = DateTime.UtcNow;

                        Console.WriteLine(
                            $"Retry failed. New RetryCount: {retryEvent.RetryCount}");

                        if (retryEvent.RetryCount >= 3)
                        {
                            Console.WriteLine(
                                "Maximum retries reached. Sending to DLT.");

                            await _kafkaProducer.PublishAsync(
                                KafkaTopics.NotificationDeadLetter,
                                retryEvent,
                               retryEvent.Notification.UserId.ToString(),
                                cancellationToken);

                            Console.WriteLine(
                                "Message published to DLT.");

                            // Commit ONLY after DLT publish succeeds.
                            consumer.Commit(result);

                            continue;

                        }
                        await _kafkaProducer.PublishAsync(
       KafkaTopics.NotificationRetry,
       retryEvent,
       retryEvent.Notification.UserId.ToString(),
       cancellationToken);

                        Console.WriteLine(
                            "Message published back to retry topic by increasing retry count.");

                        // Original retry message is now safely copied.
                        consumer.Commit(result);
                    }
                }
            }
            catch (OperationCanceledException)
            {
                consumer.Close();
            }
        }
    }
}

